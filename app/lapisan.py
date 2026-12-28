"""Lapisan dari Jakarta Satu (riwayat genangan, jalur sepeda, cagar budaya, destinasi wisata) serta
curah hujan dan kualitas udara per daerah.

Berkas lapisan dibuat scripts/jakartasatu.py (web/data/*.geojson); hujan dan udara diambil lewat
pantau.py. Semua angka dihitung dari data itu, bukan oleh model.
"""

import json
import os
import re
from collections import Counter
from datetime import datetime
from statistics import median

import pantau
import terdekat

from info import wilayah
from lokasi import KOTA, lingkup, termasuk
from rute import cari_lokasi
from terdekat import kata, meter

FOLDER = os.environ.get("LAPISAN_DIR", "/web/data")
RADIUS = 1000  # meter, untuk "sekitar <tempat>" yang bukan nama wilayah
KOSONG = "data lapisan ini belum diunduh (jalankan scripts/jakartasatu.py)"
# Versi publik: hanya lapisan buatan scripts/publik.py (OpenStreetMap dan Wikipedia); sisanya dimatikan.
UMUM = pantau.UMUM
TIDAK_UMUM = {"genangan", "genangan_berulang", "sepeda"}

_isi = {}


def titik_wakil(bentuk):
    """(lat, lon) untuk menentukan wilayah: tengah kotak bidang, atau titik tengah garis."""
    c = bentuk["coordinates"]
    while isinstance(c[0][0], list):  # ambil cincin atau garis pertama
        c = c[0]
    if "LineString" in bentuk["type"]:
        lon, lat = c[len(c) // 2][:2]
        return lat, lon
    xs, ys = [p[0] for p in c], [p[1] for p in c]
    return (min(ys) + max(ys)) / 2, (min(xs) + max(xs)) / 2


def muat(nama):
    if UMUM and nama in TIDAK_UMUM:
        return None
    if nama not in _isi:
        try:
            with open(os.path.join(FOLDER, "publik" if UMUM else "", f"{nama}.geojson"), encoding="utf-8") as f:
                fitur = json.load(f)["features"]
        except (OSError, ValueError, KeyError):
            return None
        for x in fitur:
            x["_titik"] = titik_wakil(x["geometry"])
        _isi[nama] = fitur
    return _isi[nama]


def pusat(daerah):
    """(sebutan, (lat, lon)) untuk nama yang bukan wilayah resmi, atau None."""
    lokasi = cari_lokasi(daerah)
    if not lokasi:
        return None
    q = set(kata(daerah))
    if set(kata(lokasi[0])) - {"halte", "stasiun"} == q:
        return lokasi
    # Nama kawasan (Kemang, Senopati) dipakai banyak tempat; diambil titik tengahnya, bukan satu tempat saja.
    sama = [(lat, lon) for _, _, lat, lon, k in terdekat.data()["tempat"] if q <= k]
    if len(sama) < 5:
        return lokasi
    return f"kawasan {daerah.title()}", (median(a for a, _ in sama), median(o for _, o in sama))


def pilih(nama, daerah):
    """(judul, fitur di daerah itu, garis batas, jumlah wilayah) atau {"galat": ...}."""
    semua = muat(nama)
    if semua is None:
        return {"galat": KOSONG, "tanya_balik": True}
    ini = lingkup(daerah)
    if ini:
        judul, daftar = ini
        isi = [x for x in semua if termasuk(*x["_titik"], daftar)]
        garis = [c for w in daftar for c in w["garis"]] if judul != "Jakarta" else []
        return judul, isi, garis, len(daftar)
    lokasi = pusat(daerah)
    if not lokasi:
        return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": daerah}
    tempat, asal = lokasi
    return f"sekitar {tempat} (radius 1 km)", [x for x in semua if meter(asal, x["_titik"]) <= RADIUS], [], 0


def hitung(fitur, kolom, banyak=10, kosong=None):
    """[[nilai, jumlah]] terbanyak dulu; nilai kosong dilewati atau diberi nama."""
    c = Counter(x["properties"].get(kolom) or kosong for x in fitur)
    c.pop(None, None)
    return [list(v) for v in sorted(c.items(), key=lambda v: (-v[1], str(v[0])))[:banyak]]


def sebut(pasangan):
    return ", ".join(f"{a} ({b})" for a, b in pasangan)


def peta(nama, judul, isi, garis):
    # "nomor" kosong berarti tampilkan seluruh lapisan; "kotak" untuk mengarahkan pandangan peta.
    lat, lon = [x["_titik"][0] for x in isi], [x["_titik"][1] for x in isi]
    return {"lapisan": nama, "nomor": None if judul == "Jakarta" else [x["properties"]["n"] for x in isi],
            "garis": garis, "kotak": [[min(lon), min(lat)], [max(lon), max(lat)]] if isi else []}


def kali(x):
    try:
        return int(x["properties"].get("perulangan") or 0)
    except ValueError:
        return 0


def dimatikan(pesan):
    return {"galat": pesan, "teks": pesan, "tanya_balik": True}


# ---------- riwayat genangan ----------

def genangan(daerah=""):
    """Riwayat genangan (banjir) yang dicatat Dinas Sumber Daya Air."""
    if UMUM:
        return dimatikan("Riwayat genangan tidak ditampilkan di versi publik. Untuk keadaan sekarang, "
                         "tanyakan \"tinggi muka air\" atau \"curah hujan\".")
    ada = pilih("genangan", daerah)
    if isinstance(ada, dict):
        return ada
    judul, isi, garis, banyak = ada
    tahun = sorted({x["properties"]["tahun"] for x in muat("genangan") if x["properties"].get("tahun")})
    rentang = f"{tahun[0]}–{tahun[-1]}" if tahun else "tidak disebut"
    catatan = "Ini riwayat yang tercatat, bukan ramalan; tempat tanpa catatan belum tentu bebas banjir."
    ulang = pilih("genangan_berulang", daerah)
    ulang = [] if isinstance(ulang, dict) else sorted(ulang[1], key=kali, reverse=True)
    berulang = [{"lokasi": x["properties"].get("lokasi", "tanpa nama"), "kali": kali(x),
                 "penyebab": x["properties"].get("penyebab", "")} for x in ulang[:8]]
    per_tahun = sorted(hitung(isi, "tahun", 30))
    per_daerah = hitung(isi, "kecamatan" if banyak > 1 else "kelurahan", 10) if banyak else hitung(isi, "lokasi", 5)
    penyebab = hitung(isi, "penyebab", 4)
    if isi:
        puncak = max(per_tahun, key=lambda v: v[1], default=None)
        teks = f"Di {judul} ada {len(isi)} catatan lokasi tergenang dari DSDA ({rentang})"
        teks += f", terbanyak tahun {puncak[0]} ({puncak[1]})." if puncak else "."
        if len(per_daerah) > 1:
            satuan = "Kecamatan" if banyak > 1 else "Kelurahan" if banyak else "Lokasi"
            teks += f" {satuan} dengan catatan terbanyak: {sebut(per_daerah[:3])}."
        if penyebab:
            teks += f" Penyebab yang tercatat: {sebut(penyebab[:3])}."
        if ulang:
            teks += (f" Lokasi genangan berulang: {len(ulang)}, antara lain "
                     + ", ".join(f"{x['lokasi']} ({x['kali']} kali)" for x in berulang[:3]) + ".")
    else:
        teks = f"Tidak ada catatan genangan di {judul} pada data DSDA ({rentang})."
    return {"judul": f"Riwayat genangan di {judul}", "jumlah": len(isi), "rentang": rentang,
            "per_tahun": per_tahun, "per_daerah": per_daerah, "berulang": berulang, "catatan": catatan,
            "teks": f"{teks} {catatan}", "peta": peta("genangan", judul, isi, garis)}


def genangan_dekat(lat, lon, radius=200):
    """Untuk cek lokasi: catatan genangan yang tepinya dalam radius sekian meter."""
    asal, ada = (lat, lon), []
    for x in muat("genangan") or []:
        if meter(asal, x["_titik"]) > 1500:
            continue
        c = x["geometry"]["coordinates"]
        while isinstance(c[0][0], list):
            c = c[0]
        if any(meter(asal, (p[1], p[0])) <= radius for p in c):
            ada.append(x["properties"].get("tahun"))
    if muat("genangan") is None:
        return None
    return {"radius": radius, "jumlah": len(ada), "terakhir": max((t for t in ada if t), default=None)}


# ---------- cagar budaya ----------

def cagar_budaya(daerah=""):
    """Bangunan cagar budaya (Jakarta Satu); di versi publik, peninggalan bersejarah menurut OpenStreetMap."""
    ada = pilih("cagar_budaya", daerah)
    if isinstance(ada, dict):
        return ada
    judul, isi, garis, banyak = ada
    golongan = (hitung(isi, "jenis", 6) if UMUM else hitung(isi, "golongan", 5, kosong="tanpa golongan"))
    per_daerah = hitung(isi, "kecamatan" if banyak > 1 else "kelurahan", 10)
    daftar = sorted(({"nama": x["properties"].get("nama", "tanpa nama"), "alamat": x["properties"].get("alamat", ""),
                      "tautan": x["properties"].get("tautan", "")} for x in isi), key=lambda d: d["nama"])[:300]
    if UMUM:
        catatan = "Sumbernya OpenStreetMap, bukan daftar resmi cagar budaya."
        # Yang punya artikel didahulukan sebagai contoh.
        contoh = [d["nama"] for d in sorted(daftar, key=lambda d: not d["tautan"])][:5]
        teks = (f"Di {judul} terpetakan {len(isi)} bangunan dan tugu bersejarah. Jenis: {sebut(golongan[:4])}. "
                f"Antara lain: {', '.join(contoh)}. {catatan}" if isi else
                f"Tidak ada bangunan atau tugu bersejarah terpetakan di {judul}. {catatan}")
        return {"judul": f"Bangunan dan tugu bersejarah di {judul}", "jumlah": len(isi), "golongan": golongan,
                "per_daerah": per_daerah, "daftar": daftar, "teks": teks,
                "peta": peta("cagar_budaya", judul, isi, garis)}
    if isi:
        teks = f"Di {judul} tercatat {len(isi)} bangunan cagar budaya. Golongan: {sebut(golongan)}."
        if banyak > 1:
            teks += f" Terbanyak di kecamatan {sebut(per_daerah[:3])}."
        # Nama seperti "Bangunan No. 27" tidak memberi gambaran, jadi tidak dipakai sebagai contoh.
        contoh = [d["nama"] for d in daftar if not re.match(r"(bangunan|rumah|toko)\b", d["nama"], re.I)]
        if contoh:
            teks += f" Antara lain: {', '.join(contoh[:5])}."
    else:
        teks = f"Tidak ada bangunan cagar budaya tercatat di {judul} pada data Jakarta Satu."
    return {"judul": f"Cagar budaya di {judul}", "jumlah": len(isi), "golongan": golongan, "per_daerah": per_daerah,
            "daftar": daftar, "teks": teks, "peta": peta("cagar_budaya", judul, isi, garis)}


# ---------- destinasi wisata ----------

JENIS_WISATA = {"kuliner": "kuliner", "belanja": "belanja", "mall": "belanja mall", "mal": "belanja mall",
                "sejarah": "sejarah", "religi": "religi", "keluarga": "keluarga", "budaya": "budaya",
                "seni": "budaya", "olahraga": "olahraga", "alam": "alam", "mice": "mice"}


def destinasi_wisata(daerah="", jenis=""):
    """Destinasi wisata (Dinas Pariwisata; versi publik OpenStreetMap), bisa disaring per jenis."""
    ada = pilih("wisata", daerah)
    if isinstance(ada, dict):
        return ada
    judul, isi, garis, _ = ada
    saring = JENIS_WISATA.get(str(jenis).lower().replace("wisata", "").strip(), "")
    if saring:
        isi = [x for x in isi if saring in x["properties"].get("jenis", "").lower()]
    label = f"Wisata {saring}" if saring else "Destinasi wisata"
    per_jenis = hitung(isi, "jenis", 12, kosong="lain-lain")
    daftar = sorted(({"nama": x["properties"].get("nama", "tanpa nama"), "jenis": x["properties"].get("jenis", ""),
                      "tautan": x["properties"].get("tautan", "")} for x in isi), key=lambda d: d["nama"])[:300]
    sumber = "OpenStreetMap" if UMUM else "data Dinas Pariwisata"
    contoh = sorted(daftar, key=lambda d: not d["tautan"]) if UMUM else daftar
    if isi:
        teks = f"{label} di {judul}: {len(isi)} tercatat."
        if not saring:
            teks += f" Terbanyak: {sebut(per_jenis[:4])}."
        teks += f" Antara lain: {', '.join(d['nama'] for d in contoh[:5])}. Jam buka dan tiket tidak ada di data."
        if UMUM:
            teks += " Sumber: OpenStreetMap."
    else:
        teks = f"Tidak ada {label.lower()} tercatat di {judul} pada {sumber}."
    peta_ini = peta("wisata", judul, isi, garis)
    if saring:
        peta_ini["nomor"] = [x["properties"]["n"] for x in isi]
    return {"judul": f"{label} di {judul}", "jumlah": len(isi), "per_jenis": per_jenis, "daftar": daftar,
            "teks": teks, "peta": peta_ini}


# ---------- jalur sepeda ----------

def panjang(bentuk):
    garis = bentuk["coordinates"] if bentuk["type"] == "MultiLineString" else [bentuk["coordinates"]]
    return sum(meter((a[1], a[0]), (b[1], b[0])) for g in garis for a, b in zip(g, g[1:]))


def jalur_sepeda(daerah=""):
    """Jalur sepeda yang tercatat Dinas Perhubungan."""
    if UMUM:
        return dimatikan("Data jalur sepeda tidak ditampilkan di versi publik.")
    ada = pilih("sepeda", daerah)
    if isinstance(ada, dict):
        return ada
    judul, isi, garis, _ = ada
    per_tipe = Counter()
    for x in isi:
        per_tipe[x["properties"].get("tipe") or "tidak disebut"] += panjang(x["geometry"])
    per_tipe = [[t, round(m / 1000, 1)] for t, m in per_tipe.most_common()]
    km = round(sum(panjang(x["geometry"]) for x in isi) / 1000, 1)
    koma = lambda v: str(v).replace(".", ",")
    catatan = "Jalur dua arah bisa tercatat sebagai dua garis, jadi panjang jalannya bisa lebih pendek."
    if isi:
        teks = (f"Di {judul} tercatat sekitar {koma(km)} km garis jalur sepeda. Jenis: "
                + ", ".join(f"{t} {koma(v)} km" for t, v in per_tipe[:3]) + f". {catatan}")
    else:
        teks = f"Tidak ada jalur sepeda tercatat di {judul} pada data Jakarta Satu."
    return {"judul": f"Jalur sepeda di {judul}", "km": km, "per_tipe": per_tipe, "catatan": catatan, "teks": teks,
            "peta": peta("sepeda", judul, isi, garis)}


# ---------- curah hujan dan kualitas udara (hasil ukur, diambil saat ditanya) ----------

def di_daerah(daftar, daerah):
    """(judul, titik di daerah itu). Kalau di sana tidak ada alat, dipakai tiga yang terdekat."""
    ll = lambda x: (x["ll"][1], x["ll"][0])
    if not daerah:
        return "Jakarta", daftar
    ini = lingkup(daerah)
    if ini:
        judul, wil = ini
        if judul == "Jakarta":
            return judul, daftar
        isi = [x for x in daftar if termasuk(*ll(x), wil)]
        if isi:
            return judul, isi
        titik = [titik_wakil({"type": "LineString", "coordinates": c}) for w in wil for c in w["garis"]]
        asal = (median(a for a, _ in titik), median(o for _, o in titik))
    else:
        lokasi = pusat(daerah)
        if not lokasi:
            return None
        judul, asal = lokasi
    dekat = sorted(daftar, key=lambda x: meter(asal, ll(x)))[:3]
    return f"sekitar {judul} (3 alat terdekat)", sorted(dekat, key=daftar.index)


def angka(v):
    return f"{v:g}".replace(".", ",")


def curah_hujan(daerah=""):
    """Hujan yang terukur hari ini di pos Posko Banjir DSDA."""
    semua = pantau.pos_hujan()
    if not semua:
        return {"galat": "data curah hujan tidak bisa diambil saat ini"}
    ada = di_daerah(semua, daerah)
    if not ada:
        return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": daerah}
    judul, isi = ada
    seluruh = judul == "Jakarta"
    dalam = [x for x in isi if x["jakarta"]] if seluruh else isi
    hulu = [x for x in isi if not x["jakarta"] and x["mm"] >= 0.5] if seluruh else []
    basah = [x for x in dalam if x["mm"] >= 0.5]
    jam = max(x["jam"] for x in isi)
    sebut_pos = lambda d: ", ".join(f"{x['nama']} {angka(x['mm'])} mm ({x['kategori'].lower()})" for x in d[:4])
    # Sambungkan dengan riwayat: pos yang sedang hujan dan daerahnya sering tergenang.
    for x in basah[:8]:
        riwayat = genangan_dekat(x["ll"][1], x["ll"][0], 1000)
        x["genangan"] = riwayat["jumlah"] if riwayat else None
    teks = f"Curah hujan hari ini di {judul}, menurut pos ukur Posko Banjir DSDA pukul {jam}: "
    if basah:
        teks += f"{len(basah)} dari {len(dalam)} pos mencatat hujan. Tertinggi: {sebut_pos(basah)}."
        if basah[0].get("genangan"):
            teks += f" Dalam 1 km dari {basah[0]['nama']} ada {basah[0]['genangan']} catatan genangan."
    else:
        teks += f"belum ada hujan tercatat di {len(dalam)} pos."
    if hulu:
        teks += f" Di hulu (luar Jakarta): {sebut_pos(hulu)}."
    minggu = sorted(dalam, key=lambda x: -x["minggu"])[:3]
    if minggu and minggu[0]["minggu"]:
        teks += " Akumulasi 7 hari tertinggi: " + ", ".join(f"{x['nama']} {angka(x['minggu'])} mm" for x in minggu) + "."
    catatan = "Angka ini hanya di titik pos ukur, dan bukan peringatan banjir."
    return {"judul": f"Curah hujan di {judul}", "jam": jam, "jumlah_basah": len(basah), "jumlah": len(dalam),
            "pos": isi, "catatan": catatan, "teks": f"{teks} {catatan}"}


def kualitas_udara(daerah=""):
    """Indeks ISPU dari stasiun pantau DLH; kalau tidak bisa diambil, perkiraan model."""
    if UMUM:
        return udara_publik(daerah)
    semua = pantau.udara_stasiun()
    if not semua:
        return pantau.udara_model()
    ada = di_daerah(semua, daerah)
    if not ada:
        return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": daerah}
    judul, isi = ada
    jam = f"{datetime.fromtimestamp(max(x['waktu'] for x in semua) / 1000, pantau.WIB):%H.%M}"
    per_kota = []
    for kota in ("Jakarta Pusat", "Jakarta Utara", "Jakarta Barat", "Jakarta Selatan", "Jakarta Timur"):
        ini = lingkup(kota)
        nilai = [x["ispu"] for x in semua if ini and termasuk(x["ll"][1], x["ll"][0], ini[1])]
        if nilai:
            tengah = round(median(nilai))
            per_kota.append({"kota": kota, "ispu": tengah, "jumlah": len(nilai),
                             "kategori": pantau.kategori(tengah, pantau.KATEGORI_ISPU)})
    if judul == "Jakarta":
        ringkas = "; ".join(f"{x['kota']} {x['kategori']} (ISPU {x['ispu']})" for x in per_kota)
        teks = f"Kualitas udara Jakarta dari {len(isi)} stasiun DLH, data terbaru pukul {jam}. Nilai tengah per kota: {ringkas}."
    else:
        teks = f"Kualitas udara di {judul}, data terbaru pukul {jam}: " + "; ".join(
            f"{x['nama']} {x['kategori']} (ISPU {x['ispu']}, {x['polutan']})" for x in isi[:4]) + "."
    buruk = [x for x in isi if x["ispu"] > 100]
    if buruk:
        teks += f" Stasiun berstatus tidak sehat atau lebih buruk: {len(buruk)}, antara lain " + ", ".join(
            f"{x['nama']} (ISPU {x['ispu']})" for x in buruk[:3]) + "."
    catatan = "ISPU: 0–50 baik, 51–100 sedang, di atas 100 tidak sehat. Nilai berlaku di sekitar stasiun."
    return {"judul": f"Kualitas udara di {judul}", "model": False, "jam": jam,
            "wilayah": per_kota if judul == "Jakarta" else [], "stasiun": isi, "catatan": catatan, "teks": teks}


def udara_publik(daerah=""):
    """Perkiraan model per kota, ditambah sensor komunitas yang ada (CC BY-SA 4.0)."""
    hasil = dict(pantau.udara_model())
    jakarta = lingkup("Jakarta")[1]
    sensor = [x for x in pantau.udara_sensor() if termasuk(x["ll"][1], x["ll"][0], jakarta)]
    if "galat" in hasil and not sensor:
        return hasil
    ada = di_daerah(sensor, daerah)
    if not ada:
        return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": daerah}
    judul, isi = ada
    wilayah_kota = hasil.get("wilayah", [])
    # Untuk kecamatan, yang ditampilkan angka kota induknya.
    kota = judul if judul in KOTA else None
    ini = lingkup(daerah)
    if not kota and ini and len(ini[1]) == 1 and ini[1][0].get("induk") in KOTA:
        kota = ini[1][0]["induk"]
    if kota:
        wilayah_kota = [x for x in wilayah_kota if x["kota"] == kota]
    teks = hasil.get("teks", "")
    if wilayah_kota and kota:
        x = wilayah_kota[0]
        teks = (f"Perkiraan model untuk {kota} sekitar pukul {x['jam']}: {x['kategori']} (AQI {x['aqi']}, "
                f"PM2,5 {angka(x['pm25'])} µg/m³). Ini hitungan model skala kasar.")
    if isi:
        teks += (f"\nSensor komunitas (jaringan AirGradient, angka belum dikalibrasi) di {judul}: " + "; ".join(
            f"{x['nama']} PM2,5 {angka(x['pm25'])} µg/m³ ({x['kategori'].lower()})" for x in isi[:4]) + ".")
    return {"judul": f"Kualitas udara di {judul}", "model": True, "wilayah": wilayah_kota, "stasiun": isi,
            "catatan": "Angka kota adalah hitungan model, bukan alat ukur. Titik di peta adalah sensor komunitas "
                       "yang belum dikalibrasi.", "teks": teks.strip()}


# ---------- pertanyaan yang jelas maksudnya: dijalankan tanpa model ----------

TOPIK = [
    ("kualitas_udara", re.compile(r"\b(kualitas udara|polusi|pm ?2 ?5|aqi|ispu)\b"
                                  r"|\budara\b.*\b(sekarang|hari ini|saat ini|bersih|kotor|sehat)\b")),
    # "Nanti/besok hujan?" adalah prakiraan (BMKG), bukan hasil ukur.
    ("curah_hujan", re.compile(r"^(?!.*\b(nanti|besok|lusa|akan|prakiraan|perkiraan|ramalan)\b)"
                               r".*(\bcurah hujan\b|\bpos hujan\b"
                               r"|\bhujan\b.*\b(sekarang|hari ini|saat ini|di mana|dimana|lebat|deras)\b"
                               r"|\b(sedang|di mana|dimana|apakah)\b.*\bhujan\b)")),
    ("genangan", re.compile(r"\b(genangan|tergenang|(rawan|riwayat|sering|langganan|pernah|daerah|titik) banjir)\b"
                            r"|\bbanjir\b.*\b(di|daerah|kelurahan|kecamatan|sekitar)\b"
                            r"|\b(di|daerah|kelurahan|kecamatan|sekitar)\b.*\bbanjir\b")),
    ("jalur_sepeda", re.compile(r"\b(jalur|lajur) sepeda\b")),
    ("cagar_budaya", re.compile(r"\bcagar budaya\b")),
    ("destinasi_wisata", re.compile(r"\b(destinasi|tempat|objek|obyek|lokasi|daftar) wisata\b"
                                    r"|\bwisata (kuliner|sejarah|religi|belanja|keluarga|alam|budaya|olahraga)\b"
                                    r"|\bwisata (apa saja )?(di|sekitar|dekat)\b")),
]
# Yang minta penjelasan, bukan data: biarkan dijawab dari artikel.
PENJELASAN = re.compile(r"\b(mengapa|kenapa|apa itu|dimaksud|pengertian|arti|cara|mengatasi|penanganan)\b"
                        r"|\bsejarah (banjir|cagar|jalur)\b|\bpenyebab banjir jakarta\b")
ISIAN = set(("apakah apa ada saja di sekitar dekat yang mana daerah wilayah kawasan paling sering rawan pernah "
             "langganan riwayat data catatan peta tampilkan tunjukkan lihat cek berapa banyak daftar tempat "
             "destinasi objek obyek lokasi titik wisata kuliner sejarah religi belanja keluarga alam budaya seni "
             "olahraga mice mall mal cagar bangunan jalur lajur sepeda genangan tergenang banjir jakarta dki ke "
             "dari dan atau itu ini dong ya kah tolong kalau bagaimana gimana "
             "kualitas udara polusi pm 2 5 aqi ispu curah hujan pos lebat deras sedang turun sekarang hari "
             "saat bersih kotor sehat tidak nggak gak mana dimana kota").split())


def daerah_dari(q):
    """Daerah yang disebut di pertanyaan ('' = seluruh Jakarta); None kalau ada sisa kata yang tidak dikenali."""
    for kota in KOTA:
        if re.search(rf"\b{kota.lower()}\b", q):
            return kota
    cocok = [w for w in wilayah() if re.search(rf"\b{' '.join(kata(w['nama']))}\b", q)]
    if cocok:
        w = max(cocok, key=lambda w: (len(w["nama"]), w["tingkat"] == "kecamatan"))
        return f"kelurahan {w['nama']}" if re.search(r"\bkelurahan\b", q) else w["nama"]
    sisa = " ".join(k for k in q.split() if k not in ISIAN)
    if not sisa:
        return ""
    return sisa if cari_lokasi(sisa) else None


def pintas(pertanyaan):
    """(nama fungsi, argumen) kalau pertanyaannya jelas soal salah satu lapisan ini."""
    q = " ".join(kata(pertanyaan))
    if len(pertanyaan) > 120 or PENJELASAN.search(q):
        return None
    nama = next((n for n, pola in TOPIK if pola.search(q)), None)
    if not nama:
        return None
    daerah = daerah_dari(q)
    if daerah is None:
        return None
    argumen = {"daerah": daerah}
    if nama == "destinasi_wisata":
        jenis = next((j for j in JENIS_WISATA if re.search(rf"\b{j}\b", q)), "")
        if jenis:
            argumen["jenis"] = jenis
    return nama, argumen
