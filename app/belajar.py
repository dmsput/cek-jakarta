"""Belajar dari pertanyaan yang gagal, tanpa melatih model.

Dua berkas di folder /belajar (satu-satunya folder yang boleh ditulis):
  gagal.jsonl   pertanyaan yang tidak terjawab: waktu, teks, sebab. Tanpa IP atau pengenal tab.
  sebutan.json  nama yang tidak dikenali -> tempat yang dipilih pengguna lewat tombol "maksud Anda".
"""

import difflib
import json
import os
import re
import time

FOLDER = os.environ.get("BELAJAR_DIR", "/belajar")
GAGAL = os.path.join(FOLDER, "gagal.jsonl")
SEBUTAN = os.path.join(FOLDER, "sebutan.json")
MAKS_LOG = 1_000_000  # byte
MAKS_SEBUTAN = 500

_isi = {}


def kunci(teks):
    return " ".join(re.findall(r"[a-z0-9]+", str(teks).lower()))


def catat(pertanyaan, sebab):
    try:
        if os.path.exists(GAGAL) and os.path.getsize(GAGAL) > MAKS_LOG:
            return
        with open(GAGAL, "a", encoding="utf-8") as f:
            f.write(json.dumps({"waktu": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                                "pertanyaan": pertanyaan, "sebab": sebab}, ensure_ascii=False) + "\n")
    except OSError as e:  # gagal mencatat tidak boleh menggagalkan jawaban
        print("tidak bisa mencatat:", e, flush=True)


def sebutan():
    try:
        with open(SEBUTAN, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _tulis(isi):
    sementara = SEBUTAN + ".baru"
    with open(sementara, "w", encoding="utf-8") as f:
        json.dump(isi, f, ensure_ascii=False, indent=1)
    os.replace(sementara, SEBUTAN)


def ingat(dicari, calon):
    try:
        isi = sebutan()
        if kunci(dicari) and (kunci(dicari) in isi or len(isi) < MAKS_SEBUTAN):
            isi[kunci(dicari)] = {k: calon[k] for k in ("nama", "lat", "lon")}
            _tulis(isi)
    except OSError as e:
        print("tidak bisa menyimpan sebutan:", e, flush=True)


def lupakan(dicari):
    isi = sebutan()
    if isi.pop(kunci(dicari), None) is None:
        return False
    _tulis(isi)
    return True


# ---------- calon "maksud Anda" ----------

def _daftar():
    """[(nama tampil, kata, lat, lon, halte?)] dari halte dan tempat OpenStreetMap."""
    if not _isi:
        import terdekat

        d = terdekat.data()
        semua = []
        for h in d["halte"]:
            lon, lat = h["geometry"]["coordinates"]
            nama = h["properties"]["nama"]
            semua.append(("halte " + nama, terdekat.kata(nama), lat, lon, True))
        semua += [(n, terdekat.kata(n), lat, lon, False) for n, _, lat, lon, _ in d["tempat"]]
        _isi["semua"] = semua
        _isi["kosakata"] = sorted({k for _, kata, *_ in semua for k in kata if len(k) > 2})
    return _isi


def saran(dicari, halte_saja=False, jumlah=3):
    """Nama yang mirip: salah ketik, kata tergabung ("pulomas"), atau singkatan ("tmii")."""
    from terdekat import UMUM, kata

    q = kata(dicari)
    khas = [k for k in q if k not in UMUM] or q
    if not khas:
        return []
    d = _daftar()
    mirip = []
    for k in khas:
        cocok = {m: difflib.SequenceMatcher(None, k, m).ratio()
                 for m in difflib.get_close_matches(k, d["kosakata"], n=6, cutoff=0.75)}
        cocok[k] = 1.0
        mirip.append(cocok)
    rapat = "".join(khas)
    singkatan = khas[0] if len(khas) == 1 and 3 <= len(khas[0]) <= 5 else None

    nilai = []
    for nama, isi, lat, lon, halte in d["semua"]:
        if halte_saja and not halte:
            continue
        skor = sum(max((c.get(w, 0) for w in isi), default=0) for c in mirip) / len(mirip)
        if len(rapat) >= 6 and rapat in "".join(isi):
            skor = max(skor, 0.95)
        if singkatan and len(isi) == len(singkatan) and "".join(w[0] for w in isi) == singkatan:
            skor = max(skor, 0.9)
        if skor >= 0.6:
            tambahan = sum(1 for w in isi if not any(w in c for c in mirip))
            nilai.append((-skor, tambahan, len(nama), nama, lat, lon))
    hasil, sudah = [], set()
    for _, _, _, nama, lat, lon in sorted(nilai):
        if kunci(nama.removeprefix("halte ")) not in sudah:
            sudah.add(kunci(nama.removeprefix("halte ")))
            hasil.append({"nama": nama, "lat": lat, "lon": lon})
            if len(hasil) == jumlah:
                break
    return hasil
