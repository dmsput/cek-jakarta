"""Alamat siaran CCTV terbaru.

Alamat siaran Jasa Marga diganti secara berkala, jadi diambil lagi dari halaman resmi Bina Marga
saat kameranya diklik. Kamera lain memakai alamat yang tersimpan.
"""

import html
import json
import os
import re
import threading
import time
import urllib.request

DAFTAR = os.environ.get("CCTV_JSON", "/web/data/cctv.json")
HALAMAN = "https://binamarga.pu.go.id/contents/cctv_tol/?id_ruas="
SIARAN = "https://jmlive.jasamarga.com/"
UMUR = 600  # detik halaman disimpan
# Tiap video di halaman diikuti judul kameranya.
PASANGAN = re.compile(r'(https://jmlive\.jasamarga\.com[^"\'<> ]+\.m3u8).*?<h5[^>]*>(.*?)</h5>', re.S)

_kamera, _halaman = {}, {}
_kunci = threading.Lock()


def rapi(nama):
    return " ".join(re.findall(r"[a-z0-9+]+", html.unescape(re.sub(r"<[^>]+>", "", nama)).lower()))


def di_halaman(alamat):
    """{nama kamera: alamat siaran} dari satu halaman ruas."""
    with _kunci:
        waktu, isi = _halaman.get(alamat, (0, {}))
        if time.monotonic() - waktu > UMUR:
            minta = urllib.request.Request(alamat, headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
            with urllib.request.urlopen(minta, timeout=20) as r:
                teks = r.read(3_000_000).decode("utf-8", "replace")
            isi = {rapi(n): u for u, n in PASANGAN.findall(teks)}
            _halaman[alamat] = (time.monotonic(), isi)
        return isi


def siaran(id_kamera):
    """Alamat siaran satu kamera dalam daftar, atau None kalau pengenalnya tidak dikenal."""
    if not _kamera:
        with open(DAFTAR, encoding="utf-8") as f:
            _kamera.update({k["id"]: k for k in json.load(f)})
    k = _kamera.get(id_kamera)
    if not k:
        return None
    if k["stream"].startswith(SIARAN) and k["halaman"].startswith(HALAMAN):
        try:
            return di_halaman(k["halaman"]).get(rapi(k["nama"]), k["stream"])
        except OSError:
            pass
    return k["stream"]
