"""Jawaban berbasis lokasi: cek satu titik, fasilitas, stasiun, ruang hijau, halte tersibuk."""

import difflib
import json
import os
import re

import cuaca as bmkg
import terdekat
from info import cari_wilayah, hari_ini, jam_hari_ini, nama_dasar, wilayah
from rute import berlaku_hari_ini, cari_lokasi, data
from terdekat import kata, meter

PENDUDUK = os.environ.get("DATA_JSON", "/hasil/penduduk.json")
STASIUN = os.environ.get("STASIUN_JSON", "/hasil/stasiun.json")
HIJAU = os.environ.get("HIJAU_JSON", "/hasil/hijau.json")
KOTA = ["Jakarta Pusat", "Jakarta Utara", "Jakarta Barat", "Jakarta Selatan", "Jakarta Timur"]
OSM = "Data fasilitas dari OpenStreetMap, bisa belum lengkap."

_fasilitas = {}


def muat(berkas):
    with open(berkas, encoding="utf-8") as f:
        return json.load(f)


# ---------- wilayah ----------

def di_dalam(lat, lon, garis):
    """Aturan ganjil-genap atas semua cincin batas."""
    dalam = False
    for cincin in garis:
        for (x1, y1), (x2, y2) in zip(cincin, cincin[1:]):
            if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
                dalam = not dalam
    return dalam


def wilayah_di(lat, lon):
    return {w["tingkat"]: w for w in wilayah() if di_dalam(lat, lon, w["garis"])}


def lingkup(teks):
    """(judul, daftar wilayah) untuk nama kelurahan, kecamatan, kota, atau Jakarta. None kalau bukan."""
    t = " ".join(k for k in kata(teks) if k not in {"di", "kota", "daerah", "wilayah", "kawasan", "administrasi"})
    kecamatan = [w for w in wilayah() if w["tingkat"] == "kecamatan"]
    if t in ("", "jakarta", "dki jakarta"):
        return "Jakarta", kecamatan
    for kota in KOTA:
        if t == kota.lower():
            return kota, [w for w in kecamatan if w["induk"] == kota]
    w, _ = cari_wilayah(teks)
    if not w:
        return None
    # "di Cilincing" biasanya berarti kecamatannya, kecuali disebut "kelurahan".
    if w["tingkat"] == "kelurahan" and "kelurahan" not in kata(teks):
        w = next((k for k in kecamatan if k["nama"] == w["nama"]), w)
    return f"{w['tingkat']} {w['nama']}", [w]


def termasuk(lat, lon, daftar):
    for w in daftar:
        if "kotak" not in w:
            xs = [x for c in w["garis"] for x, _ in c]
            ys = [y for c in w["garis"] for _, y in c]
            w["kotak"] = (min(xs), min(ys), max(xs), max(ys))
        a, b, c, d = w["kotak"]
        if a <= lon <= c and b <= lat <= d and di_dalam(lat, lon, w["garis"]):
            return True
    return False


# ---------- jarak jalan kaki ----------

def jalan(asal, tujuan):
    """(meter, menit) jalan kaki, atau None kalau tidak ada jalur."""
    try:
        r = terdekat.data()["rute"].route({
            "locations": [{"lat": asal[0], "lon": asal[1]}, {"lat": tujuan[0], "lon": tujuan[1]}],
            "costing": "pedestrian"})["trip"]["summary"]
    except RuntimeError:
        return None
    return round(r["length"] * 1000 / 10) * 10, max(1, round(r["time"] / 60))


def paling_dekat(asal, calon, banyak=1, saring=4):
    """calon: [(lat, lon, isi)] -> [(meter, menit, isi, lat, lon)] terdekat lewat jalan."""
    dekat = sorted(calon, key=lambda c: meter(asal, c[:2]))[:max(saring, banyak)]
    hasil = []
    for lat, lon, isi in dekat:
        j = jalan(asal, (lat, lon))
        if j:
            hasil.append((*j, isi, lat, lon))
    return sorted(hasil, key=lambda x: x[0])[:banyak]


# ---------- fasilitas ----------

def _nama(pola):
    return lambda n, j: j == "place_of_worship" and re.search(pola, n, re.IGNORECASE) is not None


JENIS = {
    "rumah sakit": lambda n, j: j == "hospital",
    "puskesmas": lambda n, j: "puskesmas" in n.lower() and j not in ("pharmacy", "parking"),
    "klinik": lambda n, j: j == "clinic" and "puskesmas" not in n.lower(),
    "sekolah": lambda n, j: j == "school",
    "perguruan tinggi": lambda n, j: j in ("university", "college"),
    "pasar": lambda n, j: j == "marketplace",
    "apotek": lambda n, j: j == "pharmacy",
    "masjid": _nama(r"masjid|mushol|musholl|musala|mushal"),
    "gereja": _nama(r"gereja|church"),
    "kantor polisi": lambda n, j: j == "police",
    "pemadam kebakaran": lambda n, j: j == "fire_station",
    "taman": lambda n, j: j == "park",
    "SPBU": lambda n, j: j == "fuel",
    "mal": lambda n, j: j == "mall",
    "museum": lambda n, j: j == "museum",
}
SEBUTAN_JENIS = {
    "rs": "rumah sakit", "rumahsakit": "rumah sakit", "universitas": "perguruan tinggi", "kampus": "perguruan tinggi",
    "polisi": "kantor polisi", "polsek": "kantor polisi", "polres": "kantor polisi", "damkar": "pemadam kebakaran",
    "pemadam": "pemadam kebakaran", "spbu": "SPBU", "pom bensin": "SPBU", "mall": "mal", "apotik": "apotek",
    "mushola": "masjid", "sd": "sekolah", "smp": "sekolah", "sma": "sekolah", "smk": "sekolah",
}


def cari_jenis(teks):
    t = f" {str(teks).lower()} "
    for sebutan, baku in [*SEBUTAN_JENIS.items(), *((j.lower(), j) for j in JENIS)]:
        if f" {sebutan} " in t:
            return baku
    return None


def mirip(a, b):
    """Dua nama (daftar kata berurut) menunjuk tempat yang sama."""
    # Kata pendek dan bernomor harus persis: "SMA 13" bukan "SMK 13", "Putra" bukan "Putri".
    return len(a) == len(b) and all(
        x == y or (min(len(x), len(y)) > 5 and not any(c.isdigit() for c in x + y)
                   and not (x[:-1] == y[:-1] and {x[-1], y[-1]} == {"a", "i"})
                   and difflib.SequenceMatcher(None, x, y).ratio() >= 0.8)
        for x, y in zip(a, b))


def daftar_fasilitas(jenis):
    """[(lat, lon, nama)] tanpa ganda (titik dan poligon tempat yang sama)."""
    if jenis not in _fasilitas:
        hasil, petak = [], {}
        for nama, j, lat, lon, _ in terdekat.data()["tempat"]:
            if not JENIS[jenis](nama, j):
                continue
            # "Puskesmas III Semper Barat" = "Puskesmas Semper Barat III"; salah ketik satu dua huruf juga sama.
            kata_nama = sorted(nama.lower().split())
            y, x = int(lat // 0.003), int(lon // 0.003)
            sekitar = (p for a in (y - 1, y, y + 1) for b in (x - 1, x, x + 1) for p in petak.get((a, b), ()))
            if any(mirip(kata_nama, k) and meter((lat, lon), p) < 300 for p, k in sekitar):
                continue
            petak.setdefault((y, x), []).append(((lat, lon), kata_nama))
            hasil.append((lat, lon, nama))
        _fasilitas[jenis] = hasil
    return _fasilitas[jenis]


def titik(lat, lon, nama, ket="", warna="#0b3d5c"):
    return {"ll": [lon, lat], "nama": nama, "ket": ket, "warna": warna}


def fasilitas(jenis="", daerah=""):
    """Berapa dan di mana fasilitas tertentu di suatu daerah atau dekat suatu tempat."""
    baku = cari_jenis(jenis)
    if not baku:
        return {"galat": "jenis fasilitas tidak dikenal", "daftar": list(JENIS)}
    semua = daftar_fasilitas(baku)
    daerah_ini = lingkup(daerah)
    if not daerah_ini:
        lokasi = cari_lokasi(daerah)
        if not lokasi:
            return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": daerah}
        nama, asal = lokasi
        dekat = paling_dekat(asal, semua, banyak=5, saring=8)
        baris = [{"nama": n, "meter": m, "menit": t} for m, t, n, _, _ in dekat]
        teks = (f"{baku.capitalize()} terdekat dari {nama}: "
                + ", ".join(f"{x['nama']} ({x['meter']} m)" for x in baris[:3]) + f". {OSM}")
        return {"judul": f"{baku.capitalize()} dekat {nama}", "dekat": baris, "teks": teks,
                "peta": {"asal": [asal[1], asal[0]], "titik": [titik(a, o, n) for _, _, n, a, o in dekat]}}

    judul, daftar = daerah_ini
    isi = [c for c in semua if termasuk(c[0], c[1], daftar)]
    hasil = {"judul": f"{baku.capitalize()} di {judul}", "jumlah": len(isi), "nama": sorted(c[2] for c in isi)[:300],
             "peta": {"titik": [titik(a, o, n) for a, o, n in isi[:600]],
                      "garis": [c for w in daftar for c in w["garis"]] if judul != "Jakarta" else []}}
    teks = f"Di {judul} tercatat {len(isi)} {baku}."
    if len(daftar) > 1:
        per = sorted(({"kecamatan": w["nama"], "jumlah": sum(termasuk(a, o, [w]) for a, o, _ in isi)}
                      for w in daftar), key=lambda x: (x["jumlah"], x["kecamatan"]))
        hasil["per_kecamatan"] = per
        teks += (f" Paling sedikit: {', '.join(f'{x['kecamatan']} ({x['jumlah']})' for x in per[:3])}."
                 f" Paling banyak: {', '.join(f'{x['kecamatan']} ({x['jumlah']})' for x in per[::-1][:3])}.")
    elif isi:
        teks += f" Antara lain: {', '.join(list(dict.fromkeys(hasil['nama']))[:5])}."
    hasil["teks"] = f"{teks} {OSM}"
    return hasil


# ---------- stasiun ----------

def cari_jaringan(teks):
    t = str(teks).lower()
    for kunci_, awalan in (("mrt", "MRT"), ("lrt jabodebek", "LRT Jabodebek"), ("lrt", "LRT"),
                           ("krl", "KRL"), ("commuter", "KRL"), ("whoosh", "Kereta cepat")):
        if kunci_ in t:
            return awalan
    return ""


def stasiun(tempat="", jaringan=""):
    """Stasiun MRT, LRT, KRL: yang terdekat dari suatu tempat, atau daftarnya."""
    awalan = cari_jaringan(jaringan)
    semua = [s for s in muat(STASIUN) if s["jenis"].startswith(awalan)]
    label = awalan or "rel"
    catatan = "Stasiun menurut OpenStreetMap; jadwal, tarif, dan status operasinya tidak ada di data."
    if str(tempat).strip() and " ".join(kata(tempat)) != "jakarta":
        lokasi = cari_lokasi(tempat)
        if not lokasi:
            return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": tempat}
        nama, asal = lokasi
        dekat = paling_dekat(asal, [(s["lat"], s["lon"], s) for s in semua], banyak=3, saring=5)
        if not dekat:
            return {"galat": "tidak ada stasiun yang bisa dicapai dengan berjalan kaki", "tempat": nama}
        baris = [{"nama": s["nama"], "jenis": s["jenis"], "meter": m, "menit": t} for m, t, s, _, _ in dekat]
        x = baris[0]
        teks = (f"Stasiun {label} terdekat dari {nama}: {x['nama']} ({x['jenis']}), "
                f"{x['meter']} m, sekitar {x['menit']} menit jalan kaki.")
        return {"judul": f"Stasiun dekat {nama}", "dekat": baris, "catatan": catatan, "teks": teks,
                "peta": {"asal": [asal[1], asal[0]],
                         "titik": [titik(a, o, s["nama"], s["jenis"], "#6741d9") for _, _, s, a, o in dekat]}}
    per = {}
    for s in semua:
        per.setdefault(s["jenis"], []).append(s["nama"])
    teks = "Stasiun di Jakarta: " + ", ".join(f"{j} {len(n)}" for j, n in per.items()) + ". Daftarnya ada di kotak hasil."
    return {"judul": f"Stasiun {label} di Jakarta", "per_jenis": per, "catatan": catatan, "teks": teks,
            "peta": {"titik": [titik(s["lat"], s["lon"], s["nama"], s["jenis"], "#6741d9") for s in semua]}}


# ---------- ruang hijau ----------

def ruang_hijau(daerah=""):
    """Luas ruang hijau yang terpetakan, per kecamatan atau kota."""
    semua = muat(HIJAU)
    daerah_ini = lingkup(daerah)
    if not daerah_ini:
        return {"galat": "nama daerah tidak dikenal", "dicari": daerah}
    judul, daftar = daerah_ini
    awal = ""
    if daftar[0]["tingkat"] == "kelurahan":
        awal = f"Angka per kelurahan belum ada; ini untuk kecamatan {daftar[0]['induk']}. "
        judul, nama = f"kecamatan {daftar[0]['induk']}", {daftar[0]["induk"]}
    else:
        nama = {w["nama"] for w in daftar}
    pilih = sorted((x for x in semua if x["nama"] in nama), key=lambda x: x["persen"])
    ha = sum(x["hijau_ha"] for x in pilih)
    persen = round(100 * ha / sum(x["luas_ha"] for x in pilih), 1)
    per_orang = round(ha * 1e4 / sum(x["penduduk"] for x in pilih), 1)
    teks = (f"{awal}Ruang hijau yang terpetakan di {judul}: {round(ha)} ha, {str(persen).replace('.', ',')}% "
            f"luas daratan, ±{str(per_orang).replace('.', ',')} m² per warga.")
    if len(pilih) > 1:
        ujung = lambda d: ", ".join(f"{x['nama']} {str(x['persen']).replace('.', ',')}%" for x in d)
        teks += f" Paling sedikit: {ujung(pilih[:3])}. Paling banyak: {ujung(pilih[::-1][:3])}."
    teks += " Lahan hijau yang belum dipetakan di OpenStreetMap tidak terhitung."
    garis = [c for w in wilayah() if w["tingkat"] == "kecamatan" and w["nama"] in nama for c in w["garis"]]
    return {"judul": f"Ruang hijau di {judul}", "kecamatan": pilih, "teks": teks,
            "peta": {"garis": garis if judul != "Jakarta" else []}}


# ---------- halte tersibuk ----------

def halte_tersibuk(daerah=""):
    """Halte dengan bus paling sering pada jam sibuk pagi, menurut jadwal."""
    daerah_ini = lingkup(daerah)
    if not daerah_ini:
        return {"galat": "nama daerah tidak dikenal", "dicari": daerah}
    judul, daftar = daerah_ini
    d, hari, jam = data(), hari_ini(), 7 * 3600
    per_halte = {}
    for pola in d["pola"]:
        if not berlaku_hari_ini(pola, hari):
            continue
        per_jam = sum(3600 / sela for mulai, akhir, sela in jam_hari_ini(pola, hari) if mulai <= jam < akhir and sela)
        if not per_jam:
            continue
        for h in set(pola["halte"][:-1]):  # di halte terakhir tidak ada yang naik
            isi = per_halte.setdefault(h, [0.0, set()])
            isi[0] += per_jam
            isi[1].add(pola["rute"])

    if judul != "Jakarta":
        boleh = {i for w in daftar for i in w["halte"]}
        per_halte = {h: v for h, v in per_halte.items() if h in boleh}
    # Peron bernama sama dan berdekatan dijumlahkan.
    gabung = {}
    for h, (bus, rute) in per_halte.items():
        lat, lon, nama, *_ = d["halte"][h]
        kelompok = gabung.setdefault(nama_dasar(nama), [])
        x = next((x for x in kelompok if meter((lat, lon), (x["lat"], x["lon"])) < 300), None)
        if not x:
            x = {"bus": 0.0, "rute": set(), "lat": lat, "lon": lon}
            kelompok.append(x)
        x["bus"] += bus
        x["rute"] |= rute
    urut = sorted(((n, x) for n, kelompok in gabung.items() for x in kelompok),
                  key=lambda v: (-v[1]["bus"], v[0]))[:10]
    if not urut:
        return {"galat": "tidak ada jadwal bus pukul 07.00 di daerah itu", "daerah": judul}
    baris = [{"halte": n, "bus_per_jam": round(x["bus"]), "rute": ", ".join(sorted(x["rute"]))} for n, x in urut]
    teks = (f"Halte dengan bus paling sering di {judul} (pukul 07.00–08.00, menurut jadwal): "
            + ", ".join(f"{x['halte']} (±{x['bus_per_jam']} bus/jam)" for x in baris[:3]) + ".")
    return {"judul": f"Halte tersibuk di {judul}", "halte": baris, "teks": teks,
            "catatan": "Jumlah keberangkatan menurut jadwal GTFS, semua arah; bukan hitungan di lapangan.",
            "peta": {"titik": [titik(x["lat"], x["lon"], n, f"±{round(x['bus'])} bus/jam", "#c92a2a")
                               for n, x in urut]}}


# ---------- kotak cari ----------

LABEL = {"hospital": "rumah sakit", "clinic": "klinik", "school": "sekolah", "university": "kampus",
         "college": "kampus", "marketplace": "pasar", "pharmacy": "apotek", "place_of_worship": "tempat ibadah",
         "police": "polisi", "fire_station": "pemadam kebakaran", "park": "taman", "fuel": "SPBU", "mall": "mal",
         "museum": "museum", "station": "stasiun", "halt": "stasiun", "restaurant": "rumah makan",
         "bank": "bank", "hotel": "hotel", "suburb": "daerah", "neighbourhood": "daerah", "village": "daerah"}
_saran = []


def indeks_saran():
    """[(kata, nama, keterangan, urutan, lat, lon)] dari wilayah, halte, stasiun, dan tempat."""
    if not _saran:
        baru = []
        for w in wilayah():
            xs = [x for c in w["garis"] for x, _ in c]
            ys = [y for c in w["garis"] for _, y in c]
            baru.append((kata(w["nama"]), w["nama"], f"{w['tingkat']}, {w['induk']}", 0,
                         (min(ys) + max(ys)) / 2, (min(xs) + max(xs)) / 2))
        for s in muat(STASIUN):
            baru.append((kata("stasiun " + s["nama"]), "Stasiun " + s["nama"], s["jenis"], 1, s["lat"], s["lon"]))
        for h in terdekat.data()["halte"]:
            lon, lat = h["geometry"]["coordinates"]
            nama = h["properties"]["nama"]
            baru.append((kata("halte " + nama), "Halte " + nama, "Transjakarta", 2, lat, lon))
        for nama, j, lat, lon, _ in terdekat.data()["tempat"]:
            baru.append((kata(nama), nama, LABEL.get(j, ""), 3, lat, lon))
        _saran[:] = baru
    return _saran


def saran(teks, banyak=8):
    """Calon tempat selagi mengetik: kata terakhir boleh baru sebagian."""
    q = kata(teks)
    if not q or len("".join(q)) < 3:
        return []
    utuh, awalan = set(q[:-1]), q[-1]
    cocok = [x for x in indeks_saran()
             if utuh <= set(x[0]) and any(k.startswith(awalan) for k in x[0])]
    # Yang diawali persis seperti ketikan lebih dulu, lalu yang namanya paling ringkas.
    cocok.sort(key=lambda x: (x[0][:len(q) - 1] != q[:-1] or not (x[0][len(q) - 1:] or [""])[0].startswith(awalan),
                              len(x[0]), x[3], x[1]))
    pilih = []
    for _, nama, ket, _, lat, lon in cocok:
        if not any(nama.lower() == p["nama"].lower() and meter((lat, lon), (p["lat"], p["lon"])) < 400
                   for p in pilih):
            pilih.append({"nama": nama, "ket": ket, "lat": lat, "lon": lon})
        if len(pilih) == banyak:
            break
    for p in pilih:
        # Nama yang sama dibedakan lewat kecamatannya.
        if not p["ket"].startswith(("kelurahan", "kecamatan")):
            kec = wilayah_di(p["lat"], p["lon"]).get("kecamatan")
            if kec:
                p["ket"] = f"{p['ket']} · {kec['nama']}" if p["ket"] else kec["nama"]
    return pilih


# ---------- cek satu lokasi ----------

def jangkauan_jalan(lat, lon, menit=10):
    """Cincin luar area yang bisa dicapai dengan berjalan kaki."""
    try:
        r = terdekat.data()["rute"].isochrone({"locations": [{"lat": lat, "lon": lon}], "costing": "pedestrian",
                                               "contours": [{"time": menit}], "polygons": True})
    except RuntimeError:
        return []
    return [f["geometry"]["coordinates"][0] for f in r["features"] if f["geometry"]["type"] == "Polygon"]


def cek_lokasi(tempat="", titik_peta=None, judul=""):
    """Ringkasan satu lokasi: wilayah, penduduk, halte, stasiun, fasilitas, dan cuaca terdekat."""
    if titik_peta:
        nama, asal = judul or "titik yang dipilih", titik_peta
    else:
        lokasi = cari_lokasi(tempat)
        if not lokasi:
            return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": tempat}
        nama, asal = lokasi
    w = wilayah_di(*asal)
    if "kecamatan" not in w:
        teks = "Titik itu di luar Jakarta daratan, jadi belum bisa dicek."
        return {"galat": "di luar Jakarta daratan", "tanya_balik": True, "teks": teks}
    kec, kota = w["kecamatan"]["nama"], w["kecamatan"]["induk"]
    kel = w.get("kelurahan", {}).get("nama", "")
    angka = next((k for k in muat(PENDUDUK)["kecamatan"] if k["nama"] == kec), {})

    semua_halte = terdekat.data()["halte"]
    halte = [(h["geometry"]["coordinates"][1], h["geometry"]["coordinates"][0], h) for h in semua_halte]
    brt = [c for c in halte if "BRT" in c[2]["properties"]["layanan"]]
    dekat = []

    def tambah(apa, hasil, nama_dari, warna):
        for m, t, isi, lat, lon in hasil:
            dekat.append({"apa": apa, "nama": nama_dari(isi), "meter": m, "menit": t,
                          "ll": [lon, lat], "warna": warna})

    ket_halte = lambda h: f"{h['properties']['nama']} ({h['properties']['rute']})"
    tambah("Halte", paling_dekat(asal, halte, saring=6), ket_halte, "#0b3d5c")
    dekat_brt = paling_dekat(asal, brt)
    if dekat and dekat_brt and ket_halte(dekat_brt[0][2]) == dekat[0]["nama"]:
        dekat[0]["apa"] = "Halte BRT"
    else:
        tambah("Halte BRT", dekat_brt, ket_halte, "#c92a2a")
    tambah("Stasiun", paling_dekat(asal, [(s["lat"], s["lon"], s) for s in muat(STASIUN)]),
           lambda s: f"{s['nama']} ({s['jenis']})", "#6741d9")
    for jenis, warna in (("rumah sakit", "#e8590c"), ("puskesmas", "#e8590c"), ("sekolah", "#f08c00"),
                         ("pasar", "#2b8a3e"), ("taman", "#2b8a3e")):
        tambah(jenis.capitalize(), paling_dekat(asal, daftar_fasilitas(jenis)), str, warna)

    from lapisan import genangan_dekat  # di sini, karena lapisan.py memakai fungsi dari berkas ini

    cuaca = next((x for x in bmkg.sekarang() if x["kota"] == kota), None)
    di = f"kelurahan {kel}, " if kel else ""
    teks = f"{nama[0].upper()}{nama[1:]} ada di {di}kecamatan {kec}, {kota}."
    if dekat:
        x = dekat[0]
        teks += f" Halte terdekat: {x['nama']}, {x['meter']} m ({x['menit']} menit jalan kaki)."
    banjir = genangan_dekat(*asal)
    if banjir and banjir["jumlah"]:
        teks += f" Dalam {banjir['radius']} m ada {banjir['jumlah']} catatan genangan, terakhir {banjir['terakhir']}."
    teks += " Rincian lain ada di kotak hasil."
    return {"judul": nama, "kelurahan": kel, "kecamatan": kec, "kota": kota,
            "penduduk_kecamatan": angka.get("penduduk"), "persen_brt": angka.get("persen_brt"),
            "persen_semua": angka.get("persen_semua"), "dekat": dekat, "cuaca": cuaca, "genangan": banjir, "teks": teks,
            "peta": {"asal": [asal[1], asal[0]], "area": jangkauan_jalan(*asal)}}
