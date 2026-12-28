"""Gempa dan peringatan dini (BMKG), tinggi muka air dan curah hujan (Posko Banjir DSDA Jakarta),
dan kualitas udara (stasiun DLH lewat Jakarta Satu; cadangannya model CAMS lewat Open-Meteo).

Alamatnya tetap dan tidak membawa data pengguna; hasil disimpan 10 menit.
"""

import json
import math
import os
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

GEMPA = "https://data.bmkg.go.id/DataMKG/TEWS/gempadirasakan.json"
PERINGATAN = "https://www.bmkg.go.id/alerts/nowcast/id"
PINTU_AIR = "https://poskobanjir.dsdadki.web.id/datatma.json"
HUJAN = "https://poskobanjir.dsdadki.web.id/datacurahhujan.json"
STASIUN_UDARA = ("https://jakartasatu.jakarta.go.id/server/rest/services/DLH/Kualitas_Udara/MapServer/0/query"
                 "?where=1%3D1&outFields=NAMOBJ,CO,NO2,O3,PM10,PM25,SO2,TGL,LATITUDE,LONGITUDE"
                 "&returnGeometry=false&f=json")
UMUM = os.environ.get("UMUM") == "1"
# Versi publik tidak memakai stasiun DLH: sensor komunitas di jaringan AirGradient (CC BY-SA 4.0).
SENSOR = "https://api.airgradient.com/public/api/v1/world/locations/measures/current"
# Batas atas PM2,5 (µg/m³) tiap kategori, mengikuti titik batas ISPU.
KATEGORI_PM25 = [(15.5, "Baik"), (55.4, "Sedang"), (150.4, "Tidak sehat"), (250.4, "Sangat tidak sehat"),
                 (10_000, "Berbahaya")]
# Satu titik per kota administrasi; modelnya berkisi kasar, jadi kota bersebelahan bisa sama.
TITIK_UDARA = {"Jakarta Pusat": (-6.18, 106.83), "Jakarta Utara": (-6.12, 106.88), "Jakarta Barat": (-6.17, 106.76),
               "Jakarta Selatan": (-6.26, 106.81), "Jakarta Timur": (-6.23, 106.90)}
UDARA = ("https://air-quality-api.open-meteo.com/v1/air-quality?current=pm2_5,pm10,us_aqi&timezone=Asia%2FJakarta"
         f"&latitude={','.join(str(a) for a, _ in TITIK_UDARA.values())}"
         f"&longitude={','.join(str(o) for _, o in TITIK_UDARA.values())}")
# Batas atas US AQI tiap kategori.
KATEGORI_UDARA = [(50, "Baik"), (100, "Sedang"), (150, "Tidak sehat bagi kelompok sensitif"),
                  (200, "Tidak sehat"), (300, "Sangat tidak sehat"), (10_000, "Berbahaya")]
# Batas atas curah hujan harian (mm) tiap kategori, menurut halaman Curah Hujan Posko Banjir.
KATEGORI_HUJAN = [(0.4, "Tidak hujan"), (20, "Ringan"), (50, "Sedang"), (100, "Lebat"), (150, "Sangat lebat"),
                  (10_000, "Ekstrem")]
# Batas atas indeks ISPU tiap kategori.
KATEGORI_ISPU = [(50, "Baik"), (100, "Sedang"), (199, "Tidak sehat"), (299, "Sangat tidak sehat"),
                 (10_000, "Berbahaya")]
SIMPAN_DETIK = 10 * 60
WIB = timezone(timedelta(hours=7))
MONAS = (-6.1754, 106.8272)

_simpan = {}
_kunci = threading.Lock()


def ambil(alamat, maks=400_000):
    with _kunci:
        lama = _simpan.get(alamat)
        if lama and time.monotonic() - lama[0] < SIMPAN_DETIK:
            return lama[1]
        minta = urllib.request.Request(alamat, headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
        with urllib.request.urlopen(minta, timeout=10 if maks <= 400_000 else 25) as balas:
            isi = balas.read(maks)
        _simpan[alamat] = (time.monotonic(), isi)
        return isi


def jarak_km(lat, lon):
    x = math.radians(lon - MONAS[1]) * math.cos(math.radians((lat + MONAS[0]) / 2))
    return math.hypot(x, math.radians(lat - MONAS[0])) * 6371


def gempa():
    """Gempa yang dirasakan, dari BMKG."""
    try:
        daftar = []
        for g in json.loads(ambil(GEMPA))["Infogempa"]["gempa"]:
            lat, lon = (float(x) for x in g["Coordinates"].split(","))
            daftar.append({"waktu": f"{g['Tanggal']} {g['Jam']}", "magnitudo": g["Magnitude"],
                           "kedalaman": g["Kedalaman"], "wilayah": g["Wilayah"], "dirasakan": g.get("Dirasakan", ""),
                           "km_dari_jakarta": round(jarak_km(lat, lon)), "ll": [lon, lat]})
    except (OSError, ValueError, KeyError):
        return {"galat": "data gempa BMKG tidak bisa diambil saat ini"}
    if not daftar:
        return {"galat": "daftar gempa BMKG kosong"}
    g = daftar[0]
    teks = (f"Gempa dirasakan terbaru menurut BMKG: M{g['magnitudo']}, {g['waktu']}, {g['wilayah']} "
            f"(±{g['km_dari_jakarta']} km dari Jakarta).")
    dekat = [x for x in daftar if x["km_dari_jakarta"] <= 200]
    if dekat and dekat[0] is not g:
        d = dekat[0]
        teks += f" Terbaru dalam 200 km dari Jakarta: M{d['magnitudo']}, {d['waktu']}, {d['wilayah']}."
    elif not dekat:
        teks += f" Tidak ada gempa dalam 200 km dari Jakarta di antara {len(daftar)} kejadian terakhir."
    return {"gempa": daftar, "teks": teks}


def peringatan_jakarta():
    """[{judul, isi, waktu}] peringatan dini cuaca yang judulnya menyebut Jakarta."""
    akar = ET.fromstring(ambil(PERINGATAN))
    return [{"judul": x.findtext("title", ""), "isi": " ".join(x.findtext("description", "").split()),
             "waktu": x.findtext("pubDate", "")}
            for x in akar.findall("./channel/item") if "Jakarta" in x.findtext("title", "")]


def peringatan_cuaca():
    """Peringatan dini cuaca BMKG untuk Jakarta."""
    try:
        daftar = peringatan_jakarta()
    except (OSError, ET.ParseError):
        return {"galat": "peringatan dini BMKG tidak bisa diambil saat ini"}
    if not daftar:
        return {"peringatan": [], "teks": "Saat ini tidak ada peringatan dini cuaca BMKG untuk Jakarta."}
    return {"peringatan": daftar, "teks": f"Peringatan dini BMKG: {daftar[0]['judul']}. {daftar[0]['isi']}"}


def tinggi_air():
    """Tinggi muka air di pintu air dan pompa."""
    try:
        sekarang = datetime.now(WIB).replace(tzinfo=None)
        daftar = []
        for x in json.loads(ambil(PINTU_AIR)):
            waktu = datetime.fromisoformat(x["TANGGAL"])
            if x.get("TINGGI_AIR") is None or sekarang - waktu > timedelta(hours=24):
                continue
            status = x.get("STATUS_SIAGA", "").split(":")[-1].strip()
            titik = None
            if x.get("LATITUDE") and x.get("LONGITUDE"):
                titik = [float(x["LONGITUDE"]), float(x["LATITUDE"])]
            # Angka sumber dalam milimeter (ambang Manggarai 9500 = 950 cm).
            daftar.append({"pintu": x["NAMA_PINTU_AIR"], "cm": round(x["TINGGI_AIR"] / 10),
                           "status": status, "waktu": f"{waktu:%H.%M}", "ll": titik})
    except (OSError, ValueError, KeyError, TypeError):
        return {"galat": "data tinggi muka air tidak bisa diambil saat ini"}
    if not daftar:
        return {"galat": "data tinggi muka air tidak ada yang baru"}
    daftar.sort(key=lambda x: (x["status"] == "Normal", x["status"], x["pintu"]))
    siaga = [x for x in daftar if x["status"] != "Normal"]
    teks = f"Data Posko Banjir DSDA Jakarta, pukul {max(x['waktu'] for x in daftar)}: "
    teks += (f"{len(siaga)} dari {len(daftar)} pos berstatus siaga: "
             + ", ".join(f"{x['pintu']} ({x['status']})" for x in siaga[:6]) + "."
             if siaga else f"semua {len(daftar)} pos berstatus normal.")
    teks += " Ini tinggi air di pintu air dan pompa, bukan peta genangan."
    return {"pintu": daftar, "teks": teks}


def kategori(nilai, batas):
    return next(nama for atas, nama in batas if nilai <= atas)


def letak(lat, lon):
    """[lon, lat] di sekitar Jakarta, atau None. Sebagian data sumber lintang dan bujurnya tertukar."""
    lat, lon = float(lat), float(lon)
    if lat > 90:
        lat, lon = lon, lat
    return [lon, lat] if -7.5 < lat < -5 and 106 < lon < 108 else None


def pos_hujan():
    """Akumulasi hujan hari ini di tiap pos ukur yang masih melapor, atau None kalau tidak bisa diambil."""
    try:
        sekarang = datetime.now(WIB).replace(tzinfo=None)
        daftar = []
        for x in json.loads(ambil(HUJAN)):
            mm, waktu = x.get("KETINGGIAN_HARI_INI"), x.get("TANGGAL_TERAKHIR")
            if mm is None or not waktu or not x.get("LATITUDE") or not x.get("LONGITUDE"):
                continue
            ll = letak(x["LATITUDE"], x["LONGITUDE"])
            if not ll:
                continue
            waktu = datetime.fromisoformat(waktu)
            if sekarang - waktu > timedelta(hours=6):
                continue
            daftar.append({"nama": " ".join(x["NAMA_LOKASI_PEMANTAUAN"].split()), "mm": mm,
                           "kategori": kategori(mm, KATEGORI_HUJAN), "minggu": x.get("CURAH_HUJAN_1_MINGGU") or 0,
                           "jam": f"{waktu:%H.%M}", "jakarta": "JAKARTA" in str(x.get("KOTA_KAB")).upper(),
                           "ll": ll})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return sorted(daftar, key=lambda x: (-x["mm"], -x["minggu"], x["nama"])) or None


def udara_stasiun():
    """Indeks ISPU terbaru tiap stasiun pantau DLH (paling lama 12 jam), atau None."""
    try:
        sekarang = datetime.now(WIB)
        daftar = []
        for f in json.loads(ambil(STASIUN_UDARA))["features"]:
            a = f["attributes"]
            nilai = {p: a[p] for p in ("PM25", "PM10", "SO2", "CO", "O3", "NO2") if a.get(p) is not None}
            if not nilai or not a.get("TGL") or a.get("LATITUDE") is None or a.get("LONGITUDE") is None:
                continue
            waktu = datetime.fromtimestamp(a["TGL"] / 1000, WIB)
            ll = letak(a["LATITUDE"], a["LONGITUDE"])
            if not ll or sekarang - waktu > timedelta(hours=12):
                continue
            utama = max(nilai, key=nilai.get)
            # Nama sumber diawali kode stasiun ("DKI67 RPTRA Rawajaya").
            nama = " ".join(str(a.get("NAMOBJ") or "Stasiun").split())
            kata_nama = nama.split(" ", 1)
            if len(kata_nama) > 1 and kata_nama[0][-1].isdigit():
                nama = kata_nama[1]
            daftar.append({"nama": nama, "ispu": round(nilai[utama]), "kategori": kategori(nilai[utama], KATEGORI_ISPU),
                           "polutan": "PM2.5" if utama == "PM25" else utama, "jam": f"{waktu:%H.%M}",
                           "waktu": a["TGL"], "ll": ll})
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return sorted(daftar, key=lambda x: (-x["ispu"], x["nama"])) or None


def udara_sensor():
    """PM2,5 terbaru dari sensor komunitas di jaringan AirGradient (paling lama 2 jam)."""
    try:
        sekarang = datetime.now(WIB)
        daftar = []
        for x in json.loads(ambil(SENSOR, 8_000_000)):
            lat, lon, pm = x.get("latitude"), x.get("longitude"), x.get("pm02")
            # Di bawah 1 µg/m³ tidak wajar untuk udara luar Jakarta, jadi alatnya tidak dipakai.
            if lat is None or lon is None or pm is None or pm < 1 or x.get("offline"):
                continue
            if not (-6.45 < lat < -5.9 and 106.6 < lon < 107.05):
                continue
            waktu = datetime.fromisoformat(x["timestamp"].replace("Z", "+00:00")).astimezone(WIB)
            if sekarang - waktu > timedelta(hours=2):
                continue
            daftar.append({"nama": " ".join(str(x.get("publicLocationName") or "Sensor").split())[:80],
                           "pm25": round(pm, 1), "kategori": kategori(pm, KATEGORI_PM25),
                           "penyumbang": str(x.get("publicContributorName") or "")[:60],
                           "jam": f"{waktu:%H.%M}", "ll": [lon, lat]})
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    return sorted(daftar, key=lambda x: (-x["pm25"], x["nama"]))


def udara_model():
    """PM2.5, PM10, dan indeks US AQI per kota, menurut model (bukan alat ukur di lapangan)."""
    try:
        data = json.loads(ambil(UDARA))
        daftar = []
        for kota, x in zip(TITIK_UDARA, data):
            c = x["current"]
            daftar.append({"kota": kota, "pm25": c["pm2_5"], "pm10": c["pm10"], "aqi": round(c["us_aqi"]),
                           "kategori": next(n for batas, n in KATEGORI_UDARA if c["us_aqi"] <= batas),
                           "jam": c["time"][-5:].replace(":", ".")})
    except (OSError, ValueError, KeyError, TypeError, StopIteration):
        return {"galat": "data kualitas udara tidak bisa diambil saat ini"}
    if not daftar:
        return {"galat": "data kualitas udara kosong"}
    teks = f"Perkiraan kualitas udara sekitar pukul {daftar[0]['jam']} WIB:\n" + "\n".join(
        f"- {x['kota']}: {x['kategori']} (AQI {x['aqi']}, PM2.5 {str(x['pm25']).replace('.', ',')} µg/m³)"
        for x in daftar)
    teks += "\nIni hitungan model skala kasar, bukan alat ukur di lapangan."
    return {"judul": "Kualitas udara (perkiraan model)", "model": True, "wilayah": daftar, "stasiun": [],
            "catatan": "Hitungan model skala kasar, dipakai karena data stasiun tidak bisa diambil.", "teks": teks}
