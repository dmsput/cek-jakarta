"""Cari paragraf tentang Jakarta di indeks lokal (scripts/indeks.py). Tidak memakai internet."""

import os
import re
import sqlite3

INDEKS = os.environ.get("PENGETAHUAN_DB", "/hasil/pengetahuan.sqlite")
BANYAK = 3

# Kata tanya dan kata sambung; tidak membantu mencari.
UMUM = set("""apa apakah siapa siapakah kapan dimana mana berapa bagaimana gimana mengapa kenapa yang di ke dari
itu ini ada adakah saja dan atau dengan untuk pada adalah ialah sih dong ya tolong mohon jelaskan ceritakan
sebutkan beri berikan tahu kasih tentang mengenai soal seputar info informasi data kota daerah sekarang saat
sudah belum bisa dapat saya aku kami kita anda kamu nama disebut namanya dulu pernah""".split())

# Sebutan sehari-hari ke ungkapan yang dipakai artikel.
SAMA = {
    "ulang tahun": ["ulang tahun", "hari jadi", "hut"], "ultah": ["ulang tahun", "hari jadi", "hut"],
    "hari jadi": ["hari jadi", "ulang tahun", "hut"], "monas": ["monas", "monumen nasional"],
    "asal usul": ["asal usul", "asal nama", "etimologi"], "arti nama": ["etimologi", "asal nama"],
    "pendiri": ["pendiri", "didirikan", "mendirikan"], "makanan": ["makanan", "kuliner", "masakan"],
    "tni": ["tni"], "kebun binatang": ["kebun binatang", "margasatwa"], "dufan": ["dunia fantasi", "dufan"],
    "tmii": ["taman mini"], "gbk": ["gelora bung karno"],
    # Artikel memakai "diarsiteki" untuk yang sehari-hari disebut "merancang".
    **{s: ["merancang", "dirancang", "perancang", "arsitek", "diarsiteki"]
       for s in ("merancang", "perancang", "arsitek")},
}
# Judul resmi artikel yang sehari-hari disebut lain.
ALIAS_JUDUL = {"daerah khusus ibukota jakarta": {"jakarta"}, "monumen nasional": {"monas"}}


def kata(teks):
    return re.sub(r"[^0-9a-z]+", " ", str(teks).lower()).split()


def konsep(pertanyaan):
    """Daftar konsep yang dicari; tiap konsep punya beberapa ungkapan setara."""
    teks = f" {' '.join(kata(pertanyaan))} "
    hasil = []
    for sebutan, setara in SAMA.items():
        if f" {sebutan} " in teks:
            hasil.append(setara)
            teks = teks.replace(f" {sebutan} ", " ")
    for k in teks.split():
        if len(k) > 5:
            k = re.sub(r"(nya|kah|lah)$", "", k)
        if k not in UMUM and len(k) > 1:
            hasil.append([k])
    return hasil


def ungkapan(u):
    # Kata 4 huruf atau lebih boleh berimbuhan di belakang ("lahir" cocok "lahirnya").
    return f'"{u}"*' if len(u) >= 4 else f'"{u}"'


def cocok(teks, setara):
    return any(re.search(rf"\b{re.escape(u)}" + ("" if len(u) >= 4 else r"\b"), teks) for u in setara)


def cari(pertanyaan, semua_harus_cocok=False):
    """Paling banyak BANYAK potongan teks, yang memuat konsep terbanyak didahulukan."""
    dicari = konsep(pertanyaan)
    if not dicari or not os.path.exists(INDEKS):
        return []
    db = sqlite3.connect(f"file:{INDEKS}?mode=ro&immutable=1", uri=True)
    try:
        grup = ["(" + " OR ".join(ungkapan(u) for u in s) + ")" for s in dicari]
        calon = {}
        for syarat in (" AND ".join(grup), " OR ".join(grup)):
            for r in db.execute(
                    "SELECT rowid, judul, bagian, teks, url, diambil, urut, bm25(potongan, 8.0, 3.0, 1.0) "
                    "FROM potongan WHERE potongan MATCH ? ORDER BY 8 LIMIT 150", (syarat,)):
                calon[r[0]] = r
    finally:
        db.close()

    disebut = set(kata(pertanyaan))

    def nilai(r):
        _, judul, bagian, teks, _, _, urut, bm = r
        isi = " ".join(kata(f"{judul} {bagian} {teks}"))
        n = sum(cocok(isi, s) for s in dicari)
        kj = set(kata(judul))
        alias = ALIAS_JUDUL.get(" ".join(kata(judul)), set())
        # Artikel yang judulnya memang ditanyakan lebih dipercaya, apalagi bagian pembukanya.
        judul_kena = 2 if kj <= disebut or alias & disebut else 1 if (kj - {"jakarta"}) & disebut else 0
        pembuka = 1 if judul_kena == 2 and urut == 0 else 0
        return n, judul_kena, pembuka, -bm

    urutan = sorted(calon.values(), key=nilai, reverse=True)
    if semua_harus_cocok:
        urutan = [r for r in urutan if nilai(r)[0] == len(dicari)]
    elif urutan:
        terbaik = nilai(urutan[0])[0]
        urutan = [r for r in urutan if nilai(r)[0] >= max(1, terbaik - 1)]

    pilih, per_judul = [], {}
    for r in urutan:
        if per_judul.get(r[1], 0) < 2:
            per_judul[r[1]] = per_judul.get(r[1], 0) + 1
            pilih.append({"judul": r[1], "bagian": r[2], "teks": r[3], "url": r[4], "diambil": r[5]})
        if len(pilih) == BANYAK:
            break
    return pilih


ANGKA_WAKTU = re.compile(r"\b(1[4-9]\d\d|20\d\d|januari|februari|maret|april|mei|juni|juli|agustus|september|oktober|"
                         r"november|desember)\b")


def ringkas(teks, topik, maks):
    """Bagian paragraf di sekitar kalimat yang paling cocok, supaya model tidak membaca semuanya."""
    if len(teks) <= maks:
        return teks
    kalimat = re.split(r"(?<=[.!?])\s+", teks.strip())
    dicari, waktu = konsep(topik), "kapan" in kata(topik)

    def nilai(i):
        k = " ".join(kata(kalimat[i]))
        return sum(cocok(k, s) for s in dicari) + (1 if waktu and ANGKA_WAKTU.search(k) else 0), -i

    a = b = max(range(len(kalimat)), key=nilai)
    panjang = len(kalimat[a])
    while True:
        tambah = [i for i in (b + 1, a - 1) if 0 <= i < len(kalimat) and panjang + len(kalimat[i]) < maks]
        if not tambah:
            return " ".join(kalimat[a:b + 1])[:maks]
        a, b = min(a, tambah[0]), max(b, tambah[0])
        panjang += len(kalimat[tambah[0]])


# "Ada apa saja di X?" untuk tempat yang punya artikel sendiri: dijawab dari artikelnya.
WISATA = {
    "ragunan": "Taman Margasatwa Ragunan", "ancol": "Taman Impian Jaya Ancol", "monas": "Monumen Nasional",
    "taman mini": "Taman Mini Indonesia Indah", "tmii": "Taman Mini Indonesia Indah", "kota tua": "Kota Tua Jakarta",
    "dufan": "Dunia Fantasi", "kepulauan seribu": "Kepulauan Seribu", "taman ismail marzuki": "Taman Ismail Marzuki",
    "museum nasional": "Museum Nasional Indonesia", "pasar baru": "Pasar Baru", "setu babakan": "Setu Babakan",
}
ADA_APA = re.compile(r"\bada apa\b|\bwisata\b|\bapa (saja )?(yang )?(ada|bisa dilihat|menarik)\b")
BUKAN_WISATA = re.compile(r"\b(halte|stasiun|bus|naik|rute|dekat|terdekat|sekitar|tiket|harga|tarif|jam|cuaca|macet|banjir|cctv)\b")
BAGIAN_LEWATI = re.compile(r"sejarah|jam buka|transportasi|pintu|sebelum|setelah|iklim|hidrologi|status|kontroversi|"
                           r"referensi|pembangunan|dihancurkan|administrasi|angkutan", re.IGNORECASE)

BULAN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()
# Nama pejabat tidak ada dalam bentuk daftar di artikel; diperiksa dari beberapa artikel pada 24 Desember 2026.
PEJABAT = [("Gubernur", "Pramono Anung"), ("Wakil Gubernur", "Rano Karno")]
TANYA_GUBERNUR = re.compile(r"(siapa(kah)? )?(nama )?(wakil )?gubernur( dki| daerah khusus)?( jakarta)?"
                            r"( saat ini| sekarang| kini)?( siapa)?")


def baris_artikel(syarat, isian, maks=1):
    if not os.path.exists(INDEKS):
        return []
    db = sqlite3.connect(f"file:{INDEKS}?mode=ro&immutable=1", uri=True)
    try:
        return [{"judul": j, "bagian": b, "teks": t, "url": u, "diambil": d} for j, b, t, u, d in db.execute(
            f"SELECT judul, bagian, teks, url, diambil FROM potongan WHERE {syarat} LIMIT {int(maks)}", isian)]
    finally:
        db.close()


def wisata(pertanyaan):
    q = " ".join(kata(pertanyaan))
    if not ADA_APA.search(q) or BUKAN_WISATA.search(q):
        return None
    judul = next((j for s, j in WISATA.items() if re.search(rf"\b{s}\b", q)), None)
    semua = baris_artikel("judul = ? ORDER BY urut", (judul,), 60) if judul else []
    if not semua:
        return None
    bagian = {}
    for x in semua[1:]:
        if x["bagian"] and not BAGIAN_LEWATI.search(x["bagian"]):
            bagian.setdefault(x["bagian"], x)
    teks = " ".join(re.split(r"(?<=[.!?])\s+", semua[0]["teks"].strip())[:2])
    if bagian:
        teks += f" Artikelnya juga membahas: {', '.join(list(bagian)[:5])}. Rinciannya ada di kotak sumber."
    return {"topik": pertanyaan, "teks": teks, "kutipan": [semua[0], *list(bagian.values())[:2]]}


def pejabat(pertanyaan):
    q = " ".join(kata(pertanyaan))
    if not TANYA_GUBERNUR.fullmatch(q) or not re.search(r"\b(siapa|siapakah|sekarang|saat ini|kini)\b", q):
        return None
    kutipan = [k for jabatan, nama in PEJABAT for k in baris_artikel("teks LIKE ?", (f"%{jabatan}%{nama}%",))]
    diambil = kutipan[0]["diambil"] if kutipan else "2026-12-24"
    tahun, bulan, hari = diambil[:10].split("-")
    diambil = f"{int(hari)} {BULAN[int(bulan) - 1]} {tahun}"
    (j1, n1), (j2, n2) = PEJABAT
    teks = (f"{j1} Jakarta saat ini {n1}, dengan {j2.lower()} {n2}, menurut artikel Wikipedia yang diambil {diambil}. "
            "Jabatan bisa berganti; untuk kepastiannya cek jakarta.go.id.")
    return {"topik": pertanyaan, "teks": teks, "kutipan": kutipan}


# Layanan warga: dijawab persis dari catatan/ supaya nomor dan syaratnya tidak diubah model.
LAYANAN = [(f"Layanan: {judul}", re.compile(pola)) for judul, pola in [
    ("KTP-el hilang atau rusak", r"\bktp\b.*\b(hilang|rusak|patah|buram)\b|\b(hilang|rusak)\b.*\bktp\b"),
    ("KTP-el baru", r"\b(buat|bikin|urus|mengurus|membuat|syarat|daftar|rekam|perekaman)\b.*\bktp\b|\bktp\b.*\b(baru|pertama|syarat)\b"),
    ("Perpanjang SIM", r"\b(perpanjang|perpanjangan|biaya|syarat)\b.*\bsim\b|\bsim\b.*\b(keliling|perpanjang|mati|habis|kedaluwarsa|biaya)\b"),
    ("Nomor darurat Jakarta", r"\b(nomor|telepon|telpon|call center|hubungi)\b.*\b(darurat|pemadam|damkar|polisi|kebakaran)\b"
                              r"|\b(darurat|pemadam|damkar|polisi)\b.*\b(nomor|telepon|telpon)\b|\bambulans?\b|\bkebakaran\b.*\b(lapor|hubungi)\b"),
    ("Pengaduan warga Jakarta", r"\b(lapor|melapor|laporkan|aduan|pengaduan|mengadu|komplain)\b"),
]]


def layanan(pertanyaan):
    q = " ".join(kata(pertanyaan))
    judul = next((j for j, pola in LAYANAN if pola.search(q)), None)
    baris = baris_artikel("judul = ? ORDER BY urut", (judul,)) if judul else []
    if not baris:
        return None
    teks = re.sub(r"\s*Sumber( \w+)?:\s*\S+", "", baris[0]["teks"]).strip()
    return {"topik": pertanyaan, "teks": teks, "kutipan": [{**baris[0], "teks": teks, "diambil": "2026-12-24"}]}


def cari_info(topik=""):
    """Keterangan umum tentang Jakarta dari artikel; model hanya boleh menjawab dari kutipan ini."""
    kutipan = cari(topik)
    if not kutipan:
        return {"galat": "tidak ditemukan di kumpulan artikel", "topik": topik}
    return {"topik": topik, "kutipan": kutipan}
