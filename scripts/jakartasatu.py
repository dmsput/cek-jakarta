"""Unduh lapisan terbuka dari Jakarta Satu (server peta Pemprov DKI) ke web/data/.

Syarat ketentuan Jakarta Satu (jakartasatu.jakarta.go.id/geoportal/syarat-ketentuan) melarang memperbanyak
atau menyalin layanan tanpa izin tertulis. Minta izin dulu; hasil unduhan tidak ikut git.
Hanya kolom yang disebut di bawah yang diminta: nama petugas, pelapor, foto, email, dan telepon
yang ada di sebagian layanan tidak pernah diunduh.

Pakai: python scripts/jakartasatu.py [nama lapisan ...]
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

DASAR = "https://jakartasatu.jakarta.go.id/server/rest/services"
TUJUAN = Path(__file__).resolve().parent.parent / "web" / "data"
WIB = timezone(timedelta(hours=7))

# nama berkas -> (layanan/nomor lapisan, {kolom sumber: nama di berkas}, penyederhanaan bentuk dalam derajat)
LAPISAN = {
    "genangan": ("DSDA/Genangan/MapServer/0",
                 {"TAHUN": "tahun", "TGL": "tanggal", "LOKASI": "lokasi", "WADMRW": "rw", "WADMKD": "kelurahan",
                  "WADMKC": "kecamatan", "WADMKK": "kota", "TGIGNGN": "tinggi", "TGIMAX": "tinggi_maks",
                  "DRSGNGN": "durasi", "KTGPNYB": "penyebab"}, 0.00003),
    "genangan_berulang": ("DSDA/Genangan_Berulang/MapServer/1",
                          {"LOKASI": "lokasi", "WADMKD": "kelurahan", "WADMKC": "kecamatan", "WADMKK": "kota",
                           "PERULANGAN": "perulangan", "DURASI_GEN": "durasi", "PENYEBAB_GEN": "penyebab"}, 0.00002),
    # MapServer lapisan ini mengembalikan bentuk kosong; FeatureServer-nya berisi.
    "sepeda": ("DISHUB/Jalur_Sepeda_Garis/FeatureServer/0",
               {"TIPOLOGI": "tipe", "PLKSN": "pelaksana", "THN_BGN": "tahun", "LENGTH": "panjang",
                "WADMKC": "kecamatan", "WADMKK": "kota"}, 0.00002),
    "cagar_budaya": ("CAGAR_BUDAYA/Bangunan_Cagar_Budaya/MapServer/1",
                     {"NAMOBJ": "nama", "ALAMAT": "alamat", "GOLCB": "golongan", "THNCB": "tahun",
                      "WADMKD": "kelurahan", "WADMKC": "kecamatan", "WADMKK": "kota"}, 0.00001),
    "wisata": ("Dinas_Pariwisata/Destinasi_Wiasata_View/MapServer/0",
               {"NAMA_DESTINASI": "nama", "JENIS_WISATA": "jenis", "LOKASI": "lokasi"}, 0.00003),
}


def ambil(layanan, isian):
    alamat = f"{DASAR}/{layanan}/query?{urllib.parse.urlencode(isian)}"
    minta = urllib.request.Request(alamat, headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
    with urllib.request.urlopen(minta, timeout=180) as balas:
        isi = json.load(balas)
    if "error" in isi:
        raise RuntimeError(isi["error"].get("message"))
    return isi


def unduh(nama):
    layanan, kolom, sederhana = LAPISAN[nama]
    jumlah = ambil(layanan, {"where": "1=1", "returnCountOnly": "true", "f": "json"})["count"]
    fitur, mulai = [], 0
    while mulai < jumlah:
        isi = ambil(layanan, {"where": "1=1", "outFields": ",".join(kolom), "outSR": 4326, "f": "geojson",
                              "resultOffset": mulai, "resultRecordCount": 1000, "orderByFields": "OBJECTID",
                              "maxAllowableOffset": sederhana, "geometryPrecision": 5})
        baru = isi.get("features", [])
        if not baru:
            break
        for f in baru:
            if not f.get("geometry"):
                continue
            p = f.get("properties") or {}
            rapi = {}
            for asal, jadi in kolom.items():
                v = p.get(asal)
                v = " ".join(v.split()) if isinstance(v, str) else v
                if jadi == "tanggal" and isinstance(v, (int, float)):
                    v = datetime.fromtimestamp(v / 1000, WIB).date().isoformat()
                if v not in (None, "", "-"):
                    rapi[jadi] = v
            rapi["n"] = len(fitur)  # nomor urut, dipakai peta untuk menyaring per daerah
            fitur.append({"type": "Feature", "properties": rapi, "geometry": f["geometry"]})
        mulai += len(baru)
        time.sleep(1)  # server pemerintah: jangan dibanjiri
    TUJUAN.mkdir(parents=True, exist_ok=True)
    berkas = TUJUAN / f"{nama}.geojson"
    berkas.write_text(json.dumps({"type": "FeatureCollection", "diambil": date.today().isoformat(),
                                  "sumber": f"{DASAR}/{layanan}", "features": fitur},
                                 ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{nama}: {len(fitur)} dari {jumlah} data, {berkas.stat().st_size / 1e6:.2f} MB", flush=True)


if __name__ == "__main__":
    for n in sys.argv[1:] or LAPISAN:
        unduh(n)
