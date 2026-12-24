"""Uji alur belajar: nama salah ketik -> pilihan "maksud Anda" -> diingat -> dilupakan.

Pakai selagi layanan jalan. Catatan dan sebutan yang dibuat uji ini dihapus lagi di akhir.
"""

import json
import secrets
import time
import urllib.error
import urllib.request
from pathlib import Path
import sys

# Konsol Windows bawaan tidak bisa mencetak tanda seperti panah.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ALAMAT = "http://127.0.0.1:8000/api/"
FOLDER = Path(__file__).resolve().parent.parent / "data" / "belajar"
# Model sering membetulkan salah ketik ringan sendiri, jadi dicoba sampai ada yang benar-benar gagal.
COBA = ["Halte terdekat dari grogoll petamburn", "Halte terdekat dari kampung melayuu",
        "Halte terdekat dari persahabtn"]
lulus = []


def kirim(jalur, badan):
    minta = urllib.request.Request(ALAMAT + jalur, data=json.dumps(badan).encode(),
                                   headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(minta, timeout=300) as balas:
            return balas.status, json.load(balas)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


def cek(nama, syarat, rincian=""):
    lulus.append(bool(syarat))
    print(f"{'LULUS' if syarat else 'GAGAL'}  {nama}  {rincian}")


def baca(nama):
    berkas = FOLDER / nama
    return berkas.read_text(encoding="utf-8") if berkas.exists() else ""


awal_log, awal_sebutan = baca("gagal.jsonl"), baca("sebutan.json")
sesi = secrets.token_hex(16)

for SALAH in COBA:
    _, h = kirim("chat", {"pertanyaan": SALAH, "sesi": sesi})
    if h.get("tawaran"):
        break
dicari = h["data"][0]["argumen"].get("tempat") if h.get("data") else None
tawaran = h.get("tawaran")
cek("nama salah ketik memunculkan pilihan", tawaran, f"dicari={dicari!r} calon={tawaran and tawaran['calon']}")
cek("pertanyaan gagal tercatat", SALAH in baca("gagal.jsonl")[len(awal_log):])

if tawaran:
    kode, _ = kirim("pilih", {"sesi": secrets.token_hex(16), "id": tawaran["id"], "nomor": 0})
    cek("tab lain tidak bisa memilih tawaran ini", kode == 400, kode)
    kode, _ = kirim("pilih", {"sesi": sesi, "id": tawaran["id"], "nomor": 99})
    cek("nomor di luar daftar ditolak", kode == 400, kode)
    nomor = 0
    kode, p = kirim("pilih", {"sesi": sesi, "id": tawaran["id"], "nomor": nomor})
    cek("pilihan dijawab", kode == 200 and "Halte terdekat" in p.get("jawaban", ""), p.get("jawaban"))
    cek("sebutan tersimpan", dicari and dicari.lower() in baca("sebutan.json"))
    kode, _ = kirim("pilih", {"sesi": sesi, "id": tawaran["id"], "nomor": nomor})
    cek("tawaran hanya bisa dipakai sekali", kode == 400, kode)

    time.sleep(1)
    _, u = kirim("chat", {"pertanyaan": SALAH, "sesi": secrets.token_hex(16)})
    hasil = u["data"][0]["hasil"] if u.get("data") else {}
    cek("berikutnya memakai tempat yang dipilih",
        hasil.get("tempat") == tawaran["calon"][nomor] and not u.get("tawaran"), u.get("jawaban"))
    cek("diberi tahu bahwa itu dari pilihan", hasil.get("diartikan"), hasil.get("diartikan"))

    _, l = kirim("lupakan", {"sebutan": dicari})
    cek("sebutan bisa dilupakan", l.get("dilupakan") and dicari.lower() not in baca("sebutan.json"))

# Bersihkan jejak uji.
for nama, isi in (("gagal.jsonl", awal_log), ("sebutan.json", awal_sebutan)):
    try:
        (FOLDER / nama).write_text(isi, encoding="utf-8", newline="\n") if isi else (FOLDER / nama).unlink(missing_ok=True)
    except OSError as e:
        print("tidak bisa membersihkan", nama, e)
print(f"\nlulus {sum(lulus)} dari {len(lulus)}")
