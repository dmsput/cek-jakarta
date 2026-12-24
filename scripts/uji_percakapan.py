"""Uji pertanyaan lanjutan terhadap http://localhost:8000/api/chat .

Jalankan selagi `docker compose up` berjalan, setelah scripts/penduduk.py.
"""

import json
import secrets
import urllib.request
from pathlib import Path
import sys

# Konsol Windows bawaan tidak bisa mencetak tanda seperti panah.
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

AKAR = Path(__file__).resolve().parent.parent
d = json.loads((AKAR / "data/hasil/penduduk.json").read_text(encoding="utf-8"))
kec = {k["nama"]: k for k in d["kecamatan"]}


def angka(x):
    return f"{x:g}".replace(".", ",")


def kota_brt(kota):
    pilih = [k for k in d["kecamatan"] if k["kota"] == kota]
    return angka(round(sum(k["penduduk"] * k["persen_brt"] for k in pilih) / sum(k["penduduk"] for k in pilih), 1))


# Setiap daftar adalah satu percakapan: (pertanyaan, potongan yang harus ada, potongan yang tidak boleh ada)
PERCAKAPAN = [
    [("Bagaimana akses Transjakarta di Kecamatan Cilincing?", [angka(kec["Cilincing"]["persen_semua"])], []),
     ("Kalau di Penjaringan?", [angka(kec["Penjaringan"]["persen_semua"])], [])],
    [("Halte TJ terdekat dari rumah sakit persahabatan", ["Persahabatan"], []),
     ("Kalau yang BRT?", ["Velodrome"], [])],
    [("Berapa persen penduduk Jakarta Selatan yang dekat BRT?", [kota_brt("Jakarta Selatan")], []),
     ("Kalau Jakarta Timur?", [kota_brt("Jakarta Timur")], [])],
    # Percakapan baru tidak boleh tahu isi percakapan lain.
    [("Kalau yang tadi, berapa jaraknya?", [], ["Velodrome", "Persahabatan"])],
]


def kirim(pertanyaan, sesi):
    minta = urllib.request.Request(
        "http://localhost:8000/api/chat",
        data=json.dumps({"pertanyaan": pertanyaan, "sesi": sesi}).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(minta, timeout=400) as balas:
        return json.load(balas)


lulus = jumlah = 0
for n, percakapan in enumerate(PERCAKAPAN, 1):
    sesi = secrets.token_hex(16)
    print(f"--- percakapan {n}")
    for tanya, wajib, dilarang in percakapan:
        h = kirim(tanya, sesi)
        teks = h["jawaban"].lower()
        ok = all(w.lower() in teks for w in wajib) and not any(x.lower() in teks for x in dilarang)
        lulus += ok
        jumlah += 1
        print(f"{'LULUS' if ok else 'GAGAL'}  {h['detik']:>5} dtk  {tanya}")
        print(f"      fungsi : {[(x['fungsi'], x['argumen']) for x in h['data']]}")
        print(f"      jawaban: {h['jawaban']}")
print(f"\nlulus {lulus} dari {jumlah}")

# Pertanyaan uji jangan ikut tercatat sebagai pertanyaan pengguna yang gagal.
CATATAN = Path(__file__).resolve().parent.parent / "data/belajar/gagal.jsonl"
if CATATAN.exists():
    uji = {t for p in PERCAKAPAN for t, _, _ in p}
    sisa = [b for b in CATATAN.read_text(encoding="utf-8").splitlines() if json.loads(b)["pertanyaan"] not in uji]
    CATATAN.write_text("".join(b + "\n" for b in sisa), encoding="utf-8", newline="\n")
