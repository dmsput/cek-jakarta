"""Cari rute Transjakarta antar dua tempat, paling banyak tiga kali naik bus.

Waktu di bus diambil dari GTFS, waktu tunggu dikira dari jarak antarbus di GTFS. Kemacetan tidak dihitung.
"""

import json
import math
import os
from bisect import insort
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import terdekat
from terdekat import UMUM, cari_tempat, kata, meter

POLA = os.environ.get("POLA_JSON", "/hasil/pola.json")

# Menunggu dikira setengah jarak antarbus. Untuk BRT urutan sering-jarangnya di jadwal cocok dengan rekaman
# posisi bus; untuk layanan lain tidak, jadi di luar BRT waktu tunggu tidak pernah dianggap di bawah 8 menit.
TUNGGU_MIN = {"BRT": 3}
TUNGGU_MIN_LAIN = 8
TUNGGU_MAKS = 20      # juga dipakai kalau menurut jadwal rutenya sedang tidak jalan
MAKS_NAIK = 3
MAKS_JALAN = 900      # meter jalan kaki dari tempat ke halte
MAKS_JALAN_BRT = 1300 # untuk BRT orang lazim berjalan sedikit lebih jauh
MAKS_PINDAH = 250     # meter garis lurus antar halte saat pindah
METER_PER_MENIT = 85  # 5,1 km/jam
BELOK = 1.3           # perkiraan jalan sebenarnya dibanding garis lurus
# Layanan premium atau antarkota jarang jadi pilihan pertama.
BEBAN = {"Royaltrans": 20, "Transjabodetabek": 5}
TIDAK_DIPAKAI = {"Bus Wisata"}
# Jadwal GTFS menganggap semua bus sekitar 12 km/jam, terlalu lambat. Tiap ruas antar halte, sekian menit
# pertama waktu jadwal dikali DALAM_KOTA dan sisanya dikali LANCAR. Angka dari
# github.com/darren7753/Jakarta-Public-Transport (MIT, (c) Mathew Darren Kusuma); lihat README.
PANJANG, DALAM_KOTA, LANCAR = 6, 0.68, 0.33

_isi = {}


def waktu_nyata(menit):
    """Menit kumulatif per halte menurut jadwal -> perkiraan menit yang benar-benar ditempuh."""
    hasil = [menit[0]]
    for a, b in zip(menit, menit[1:]):
        x = b - a
        hasil.append(hasil[-1] + min(x, PANJANG) * DALAM_KOTA + max(x - PANJANG, 0) * LANCAR)
    return hasil


def data():
    if _isi:
        return _isi
    with open(POLA, encoding="utf-8") as f:
        isi = json.load(f)
    halte = isi["halte"]
    for pola in isi["pola"]:
        pola["menit"] = waktu_nyata(pola["menit"])
    lewat = defaultdict(list)
    posisi = []  # per pola: halte -> urutan ke berapa
    for p, pola in enumerate(isi["pola"]):
        posisi.append(defaultdict(list))
        for i, h in enumerate(pola["halte"]):
            lewat[h].append((p, i))
            posisi[p][h].append(i)
    petak = defaultdict(list)
    for h, (lat, lon, *_) in halte.items():
        petak[(int(lat / 0.003), int(lon / 0.003))].append(h)
    induk = defaultdict(list)
    for h, v in halte.items():
        if v[3]:
            induk[v[3]].append(h)
    dekat = {}
    for h, (lat, lon, _, ortu) in halte.items():
        a, b = int(lat / 0.003), int(lon / 0.003)
        calon = {x for i in (-1, 0, 1) for j in (-1, 0, 1) for x in petak.get((a + i, b + j), ())}
        calon.update(induk.get(ortu, ()) if ortu else ())
        dekat[h] = []
        for x in calon:
            if x != h:
                d = meter((lat, lon), halte[x][:2])
                if d <= MAKS_PINDAH or (ortu and halte[x][3] == ortu):
                    dekat[h].append((x, d))
    _isi.update(halte=halte, pola=isi["pola"], lewat=lewat, posisi=posisi, dekat=dekat)
    return _isi


def menit_jalan(d):
    """d = meter jalan kaki."""
    return d / METER_PER_MENIT


def cari_lokasi(teks):
    """(nama, (lat, lon)) dari nama halte yang persis, lalu tempat di OpenStreetMap."""
    q = set(kata(teks))
    khas = q - UMUM or q
    if not khas:
        return None
    semua = terdekat.data()["halte"]

    def titik_halte(pilih):
        brt = [h for h in pilih if "BRT" in h["properties"]["layanan"]] or pilih
        lon, lat = brt[0]["geometry"]["coordinates"]
        return "halte " + brt[0]["properties"]["nama"], (lat, lon)

    # "rumah sakit X" tidak boleh dianggap sama dengan halte bernama X, jadi semua kata dibandingkan.
    lengkap = q - {"halte", "tj", "transjakarta", "di", "dari"}
    persis = [h for h in semua if set(kata(h["properties"]["nama"])) - {"halte"} == lengkap]
    if persis:
        return titik_halte(persis)
    tempat = cari_tempat(teks)
    if tempat:
        return tempat[0][0], (tempat[0][2], tempat[0][3])
    mengandung = [h for h in semua if khas <= set(kata(h["properties"]["nama"]))]
    if mengandung:
        return titik_halte(sorted(mengandung, key=lambda h: len(h["properties"]["nama"])))
    return None


def halte_sekitar(titik):
    """[(halte, meter jalan kaki)] menurut graf Valhalla, bukan garis lurus."""
    d = data()
    halte = d["halte"]
    jarak = sorted((meter(titik, v[:2]), h) for h, v in halte.items())
    calon = [h for m, h in jarak if m <= MAKS_JALAN_BRT][:150] or [h for _, h in jarak[:3]]
    try:
        matriks = terdekat.data()["rute"].matrix({
            "sources": [{"lat": titik[0], "lon": titik[1]}],
            "targets": [{"lat": halte[h][0], "lon": halte[h][1]} for h in calon],
            "costing": "pedestrian"})["sources_to_targets"][0]
        nyata = [(h, m["distance"] * 1000) for h, m in zip(calon, matriks) if m.get("distance") is not None]
    except RuntimeError:
        nyata = [(h, meter(titik, halte[h][:2]) * BELOK) for h in calon]
    brt = {h for h in calon if any(d["pola"][p]["jenis"] == "BRT" for p, _ in d["lewat"].get(h, ()))}
    dipilih = [(h, m) for h, m in nyata if m <= (MAKS_JALAN_BRT if h in brt else MAKS_JALAN)]
    return dipilih or sorted(nyata, key=lambda x: x[1])[:3]


def berlaku_hari_ini(pola, hari_ini):
    tanggal = hari_ini.strftime("%Y%m%d")
    return any(mulai <= tanggal <= akhir and hari[hari_ini.weekday()] for mulai, akhir, hari in pola["hari"])


def antarbus(pola, saat):
    """Menit antar bus pola ini pada jam tersebut menurut jadwal; tak hingga kalau tidak sedang jalan."""
    tanggal, hari = saat.strftime("%Y%m%d"), saat.weekday()
    detik = saat.hour * 3600 + saat.minute * 60 + saat.second
    return min((jarak / 60 for (mulai, akhir, pakai), a, b, jarak in pola["jam"]
                if mulai <= tanggal <= akhir and pakai[hari] and a <= detik <= b), default=math.inf)


def tunggu(p, i, k, sela):
    """Menit menunggu di halte ke-i pola p untuk turun di halte ke-k. sela = antarbus() tiap pola.

    Semua rute sejenis yang juga membawa ke sana ikut dihitung. Variasi satu rute tidak dijumlahkan,
    cukup yang tersering: kalau dijumlahkan, bus yang terlihat di rekaman jauh lebih sedikit.
    """
    d = data()
    pola = d["pola"][p]
    dari, ke = pola["halte"][i], pola["halte"][k]
    batas = (pola["menit"][k] - pola["menit"][i]) * 1.3 + 3  # yang jalannya memutar tidak dihitung
    per_rute = {}
    for q, a in d["lewat"][dari]:
        lain = d["pola"][q]
        if lain["jenis"] != pola["jenis"]:
            continue
        if any(b > a and lain["menit"][b] - lain["menit"][a] <= batas for b in d["posisi"][q].get(ke, ())):
            per_rute[lain["rute"]] = min(sela[q], per_rute.get(lain["rute"], math.inf))
    laju = sum(1 / x for x in per_rute.values())
    menit = 0.5 / laju if laju else TUNGGU_MAKS
    return min(TUNGGU_MAKS, max(TUNGGU_MIN.get(pola["jenis"], TUNGGU_MIN_LAIN), menit))


def telusuri(asal, tujuan, hari_ini):
    """Cara RAPTOR: tiap putaran menambah satu kali naik. Label = (menit, langkah, label sebelumnya)."""
    d = data()
    label = {h: (menit_jalan(j), None, None) for h, j in halte_sekitar(asal)}
    akhir = halte_sekitar(tujuan)
    ditandai = set(label)
    hasil = []
    sela = [antarbus(pola, hari_ini) for pola in d["pola"]]
    sudah = {}  # (pola, naik, turun) -> menit menunggu
    for _ in range(MAKS_NAIK):
        baru = dict(label)
        naik_di = {}  # pola -> posisi paling awal yang bisa dinaiki
        for h in ditandai:
            for p, i in d["lewat"].get(h, ()):
                naik_di[p] = min(i, naik_di.get(p, i))
        diperbarui = set()
        for p, mulai in naik_di.items():
            pola = d["pola"][p]
            if pola["jenis"] in TIDAK_DIPAKAI or not berlaku_hari_ini(pola, hari_ini):
                continue
            beban = BEBAN.get(pola["jenis"], 0)
            tercepat = beban + TUNGGU_MIN.get(pola["jenis"], TUNGGU_MIN_LAIN)
            selisih = TUNGGU_MAKS - TUNGGU_MIN.get(pola["jenis"], TUNGGU_MIN_LAIN)
            menit = pola["menit"]
            calon = []  # (menit saat sampai di halte naik dikurangi menit pola, posisi), terkecil dulu
            for i in range(mulai, len(pola["halte"])):
                h = pola["halte"][i]
                batas = baru.get(h, (math.inf,))[0] - 0.01
                for dasar, a in calon:
                    if dasar + tercepat + menit[i] >= batas:
                        break
                    if (p, a, i) not in sudah:
                        sudah[p, a, i] = tunggu(p, a, i, sela)
                    tiba = dasar + beban + sudah[p, a, i] + menit[i]
                    if tiba < batas:
                        baru[h] = (tiba, ("naik", p, a, i, sudah[p, a, i]), label[pola["halte"][a]])
                        diperbarui.add(h)
                        batas = tiba - 0.01
                if h in label:
                    insort(calon, (label[h][0] - menit[i], i))
                    # yang tertinggal lebih dari selisih waktu tunggu tidak mungkin menang lagi
                    while calon[-1][0] > calon[0][0] + selisih:
                        calon.pop()
        for h in list(diperbarui):
            for x, j in d["dekat"][h]:
                tiba = baru[h][0] + menit_jalan(j * BELOK) + 1
                if tiba < baru.get(x, (math.inf,))[0] - 0.01:
                    baru[x] = (tiba, ("jalan", h, x, j), baru[h])
                    diperbarui.add(x)
        label, ditandai = baru, diperbarui
        selesai = [(label[h][0] + menit_jalan(j), h) for h, j in akhir if h in label and label[h][1]]
        if selesai:
            total, h = min(selesai)
            if not hasil or total < hasil[-1][0] - 8:  # tambah pindah hanya kalau jelas lebih cepat
                hasil.append((total, h, label[h]))
    return hasil


def jalan_nyata(a, b):
    """Jarak jalan kaki menurut graf Valhalla, dibulatkan 10 m."""
    try:
        r = terdekat.data()["rute"].route({
            "locations": [{"lat": a[0], "lon": a[1]}, {"lat": b[0], "lon": b[1]}],
            "costing": "pedestrian"})["trip"]["summary"]
        return round(r["length"] * 100) * 10
    except RuntimeError:
        return round(meter(a, b) * BELOK / 10) * 10


def susun(label, asal, tujuan, hari_ini):
    d = data()
    rantai = []
    while label[1]:
        rantai.append(label[1])
        label = label[2]
    rantai.reverse()

    langkah, garis, titik = [], [], []
    nama = lambda h: d["halte"][h][2]
    letak = lambda h: tuple(d["halte"][h][:2])
    naik_ke = 0
    for leg in rantai:
        if leg[0] == "jalan":
            _, dari, ke, j = leg
            if nama(dari) != nama(ke):
                langkah.append(f"Pindah jalan kaki ±{round(j / 10) * 10} m ke halte {nama(ke)}.")
            continue
        _, p, i, k, menunggu = leg
        pola = d["pola"][p]
        dari, ke = pola["halte"][i], pola["halte"][k]
        if not naik_ke:
            jauh = jalan_nyata(asal, letak(dari))
            langkah.append(f"Jalan kaki ±{jauh} m ke halte {nama(dari)}." if jauh >= 30
                           else f"Mulai dari halte {nama(dari)}.")
        naik_ke += 1
        # Rute lain yang juga menghubungkan dua halte ini.
        setara = {pola["rute"]}
        for q, a in d["lewat"].get(dari, ()):
            lain = d["pola"][q]
            if (lain["jenis"] == pola["jenis"] and ke in lain["halte"][a + 1:]
                    and berlaku_hari_ini(lain, hari_ini)):
                setara.add(lain["rute"])
        lain = sorted(setara - {pola["rute"]})
        atau = f" (bisa juga {', '.join(lain)})" if lain else ""
        lama = max(1, round(pola["menit"][k] - pola["menit"][i]))
        langkah.append(
            f"Naik {pola['rute']}{atau} [{pola['jenis']}] arah {nama(pola['halte'][-1])}, "
            f"turun di {nama(ke)} ({k - i} halte, ±{lama} menit di bus, tunggu ±{round(menunggu)} menit).")
        garis.append(pola["garis"][pola["indeks"][i]:pola["indeks"][k] + 1])
        titik += [[letak(dari)[1], letak(dari)[0]], [letak(ke)[1], letak(ke)[0]]]
        terakhir = ke
    jauh = jalan_nyata(letak(terakhir), tujuan)
    if jauh >= 30:
        langkah.append(f"Jalan kaki ±{jauh} m ke tujuan.")
    return {"kali_naik": naik_ke, "langkah": langkah}, garis, titik


# Kata yang tidak menunjuk tempat tertentu; model kadang mengisinya sendiri saat asal tidak disebut.
BUKAN_TEMPAT = {"jakarta", "dki", "sini", "sana", "situ", "saya", "lokasi", "posisi", "tempat",
                "rumah", "sekarang", "di", "dari"}


def cari_rute(asal="", tujuan=""):
    if not set(kata(asal)) - BUKAN_TEMPAT:
        return {"galat": "asal belum disebut", "tanya_balik": True,
                "teks": "Anda mau berangkat dari mana?"}
    a, b = cari_lokasi(asal), cari_lokasi(tujuan)
    for teks, hasil in ((asal, a), (tujuan, b)):
        if not hasil:
            return {"galat": "tempat tidak ditemukan", "dicari": teks}
    (nama_a, titik_a), (nama_b, titik_b) = a, b
    hari_ini = datetime.now(timezone(timedelta(hours=7)))
    temuan = telusuri(titik_a, titik_b, hari_ini)
    lurus = meter(titik_a, titik_b)
    if not temuan:
        return {"galat": f"tidak ada rute dengan paling banyak {MAKS_NAIK} kali naik",
                "asal": nama_a, "tujuan": nama_b}

    pilihan, peta = [], None
    for total, _, label in sorted(temuan)[:2]:
        isi, garis, titik = susun(label, titik_a, titik_b, hari_ini)
        isi["perkiraan_menit"] = round(total)
        pilihan.append(isi)
        if peta is None:
            peta = {"asal": [titik_a[1], titik_a[0]], "tujuan": [titik_b[1], titik_b[0]],
                    "garis": garis, "halte": titik}

    bagian = [f"Dari {nama_a} ke {nama_b}:"]
    if lurus < 1000:
        bagian.append(f"Jaraknya hanya sekitar {round(lurus / 10) * 10} m garis lurus, jalan kaki bisa lebih praktis.")
    for n, p in enumerate(pilihan, 1):
        kepala = f"Pilihan {n}" if len(pilihan) > 1 else "Rute"
        bagian.append(f"\n{kepala} (±{p['perkiraan_menit']} menit, {p['kali_naik']} kali naik):")
        bagian += [f"{i}. {s}" for i, s in enumerate(p["langkah"], 1)]
    catatan = ("Waktu di bus dari jadwal GTFS yang dikoreksi, waktu tunggu dikira dari seringnya bus lewat menurut "
               "jadwal saat ini; kemacetan dan gangguan layanan tidak dihitung.")
    return {"asal": nama_a, "tujuan": nama_b, "pilihan": pilihan, "catatan": catatan,
            "teks": "\n".join(bagian), "peta": peta}
