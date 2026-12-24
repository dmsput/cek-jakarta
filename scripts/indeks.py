"""Buat indeks pencarian dari artikel dan catatan tentang Jakarta.

Pakai: python indeks.py
Masukan : data/pengetahuan/wikipedia.jsonl (dari artikel.py) dan berkas .md/.txt
          buatan sendiri di folder yang sama (baris pertama judul; boleh ada "Sumber: ...")
Keluaran: data/hasil/pengetahuan.sqlite
"""

import json
import os
import re
import sqlite3
from pathlib import Path

PROYEK = Path(__file__).resolve().parent.parent
FOLDER = PROYEK / "data" / "pengetahuan"
TUJUAN = PROYEK / "data" / "hasil" / "pengetahuan.sqlite"
PANJANG = 900  # huruf per potongan
BUANG = {"referensi", "pranala luar", "lihat pula", "catatan", "catatan kaki", "daftar pustaka", "galeri",
         "bacaan lanjutan", "rujukan", "sumber", "bibliografi"}
JUDUL_BAGIAN = re.compile(r"^(={2,6})\s*(.*?)\s*\1\s*$")


def potong(teks):
    """Hasilkan (nama bagian, potongan teks), memotong di batas baris atau kalimat."""
    bagian, isi, buang_dalam = "", "", None

    def keluarkan():
        if len(isi.strip()) >= 80:
            yield bagian, isi.strip()

    for baris in teks.split("\n"):
        m = JUDUL_BAGIAN.match(baris)
        if m:
            yield from keluarkan()
            isi, tingkat, bagian = "", len(m[1]), m[2]
            if buang_dalam and tingkat <= buang_dalam:
                buang_dalam = None
            if bagian.lower() in BUANG:
                buang_dalam = tingkat
            continue
        if buang_dalam or not baris.strip():
            continue
        for kalimat in re.split(r"(?<=[.!?])\s+", baris.strip()):
            if isi and len(isi) + len(kalimat) > PANJANG:
                yield from keluarkan()
                isi = ""
            isi += kalimat[:PANJANG] + " "
    yield from keluarkan()


def artikel():
    berkas = FOLDER / "wikipedia.jsonl"
    if berkas.exists():
        sudah = set()
        for baris in berkas.read_text(encoding="utf-8").split("\n"):
            try:
                a = json.loads(baris)
            except ValueError:  # baris kosong, atau sedang ditulis artikel.py
                continue
            if a["judul"] not in sudah:  # pengalihan bisa membuat judul ganda
                sudah.add(a["judul"])
                yield a["judul"], a["url"], a["diambil"], a["teks"]
    # catatan/ ikut di repo (ditulis tangan); data/pengetahuan/ untuk catatan pribadi.
    for f in sorted([*FOLDER.glob("*"), *(PROYEK / "catatan").glob("*.md")]):
        if f.suffix.lower() in (".md", ".txt") and f.name != "sudah.txt":
            judul, _, teks = f.read_text(encoding="utf-8").strip().partition("\n")
            sumber = re.search(r"(?mi)^Sumber:\s*(.+)$", teks)
            yield judul.lstrip("# ").strip(), sumber[1].strip() if sumber else f"catatan: {f.name}", "", teks


def main():
    sementara = TUJUAN.with_suffix(".baru")
    sementara.unlink(missing_ok=True)
    db = sqlite3.connect(sementara)
    db.execute("CREATE VIRTUAL TABLE potongan USING fts5(judul, bagian, teks, url UNINDEXED, "
               "diambil UNINDEXED, urut UNINDEXED, tokenize='unicode61 remove_diacritics 2')")
    n_artikel = n_potong = 0
    for judul, url, diambil, teks in artikel():
        n_artikel += 1
        for urut, (bagian, isi) in enumerate(potong(teks)):
            db.execute("INSERT INTO potongan VALUES (?,?,?,?,?,?)", (judul, bagian, isi, url, diambil, urut))
            n_potong += 1
    db.execute("INSERT INTO potongan(potongan) VALUES ('optimize')")
    db.commit()
    db.close()
    os.replace(sementara, TUJUAN)
    print(f"artikel  : {n_artikel}\npotongan : {n_potong}\nindeks   : {TUJUAN.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
