"""Prakiraan cuaca lima kota Jakarta dari BMKG (data terbuka, wajib mencantumkan sumber).

Satu-satunya permintaan ke internet dari layanan ini: alamatnya tetap, tanpa data pengguna,
dan hasilnya disimpan 30 menit.
"""

import json
import threading
import time
import urllib.request
from datetime import datetime, timedelta, timezone

ALAMAT = "https://www.bmkg.go.id/publik/cuaca/"
# Satu kelurahan sebagai wakil tiap kota.
WILAYAH = {"Jakarta Pusat": "31.71.03.1001", "Jakarta Utara": "31.72.01.1001", "Jakarta Barat": "31.73.01.1001",
           "Jakarta Selatan": "31.74.01.1001", "Jakarta Timur": "31.75.01.1001"}
SIMPAN_DETIK = 30 * 60
WIB = timezone(timedelta(hours=7))

_simpan = {"waktu": 0.0, "data": {}}
_kunci = threading.Lock()


def ambil(kode):
    minta = urllib.request.Request(ALAMAT + kode, headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
    with urllib.request.urlopen(minta, timeout=10) as balas:
        d = json.loads(balas.read(200_000))
    return d["lokasi"]["desa"], [x for hari in d["data"][0]["cuaca"] for x in hari]


def semua():
    """{kota: (kelurahan, daftar prakiraan)}; kota yang gagal dilewati."""
    with _kunci:
        if time.monotonic() - _simpan["waktu"] > SIMPAN_DETIK or not _simpan["data"]:
            baru = {}
            for kota, kode in WILAYAH.items():
                try:
                    baru[kota] = ambil(kode)
                except (OSError, ValueError, KeyError, IndexError):
                    continue
            if baru:
                _simpan.update(waktu=time.monotonic(), data=baru)
        return _simpan["data"]


def sekarang():
    """Prakiraan yang jamnya paling dekat dengan saat ini."""
    kini = datetime.now(timezone.utc)
    hasil = []
    for kota, (kelurahan, daftar) in semua().items():
        waktu = lambda x: datetime.strptime(x["utc_datetime"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        x = min(daftar, key=lambda x: abs(waktu(x) - kini))
        if abs(waktu(x) - kini) > timedelta(hours=6):
            continue
        hasil.append({"kota": kota, "kelurahan": kelurahan, "suhu": x["t"], "lembap": x["hu"],
                      "kode": x["weather"], "cuaca": x["weather_desc"],
                      "jam": waktu(x).astimezone(WIB).strftime("%H.%M")})
    return hasil


def cuaca():
    """Untuk chat: prakiraan cuaca Jakarta saat ini."""
    daftar = sekarang()
    if not daftar:
        return {"galat": "prakiraan BMKG tidak bisa diambil saat ini"}
    teks = f"Prakiraan BMKG sekitar pukul {daftar[0]['jam']} WIB:\n" + "\n".join(
        f"- {x['kota']}: {x['cuaca']}, {x['suhu']}°C" for x in daftar)
    return {"wilayah": daftar, "teks": teks}
