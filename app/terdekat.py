"""Cari tempat bernama, lalu halte Transjakarta terdekat menurut jarak jalan kaki."""

import json
import math
import os
import re
import threading

import belajar

TEMPAT = os.environ.get("TEMPAT_JSON", "/hasil/tempat.json")
HALTE = os.environ.get("HALTE_GEOJSON", "/web/data/halte.geojson")
GRAF = os.environ.get("VALHALLA_JSON", "/graf/valhalla.json")

SAMA = {"rs": "rumah sakit", "rsu": "rumah sakit", "rsud": "rumah sakit", "rsup": "rumah sakit",
        "rsia": "rumah sakit", "monas": "monumen nasional", "st": "stasiun", "sta": "stasiun", "univ": "universitas", "mol": "mall"}
# Kata yang terlalu umum untuk membedakan satu tempat dari yang lain.
UMUM = {"rumah", "sakit", "umum", "pusat", "halte", "tj", "transjakarta", "di", "dari", "dekat",
        "terdekat", "jakarta", "daerah", "nasional"}

_isi = {}
_kunci = threading.Lock()


class Bergiliran:
    """Mesin rute tidak dijamin aman dipanggil bersamaan, jadi dipanggil satu per satu."""

    def __init__(self, mesin):
        self.mesin, self.kunci = mesin, threading.Lock()

    def __getattr__(self, nama):
        fungsi = getattr(self.mesin, nama)

        def panggil(*argumen):
            with self.kunci:
                return fungsi(*argumen)

        return panggil


def kata(teks):
    pecah = re.findall(r"[a-z0-9]+", str(teks).lower())
    return [k for p in pecah for k in SAMA.get(p, p).split()]


def meter(a, b):
    """Jarak garis lurus antara dua pasang (lat, lon)."""
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    y = math.radians(b[0] - a[0])
    return math.hypot(x, y) * 6_371_000


def data():
    with _kunci:
        if not _isi:
            from valhalla import Actor

            with open(TEMPAT, encoding="utf-8") as f:
                tempat = [(n, j, lat, lon, set(kata(n))) for n, j, lat, lon in json.load(f)]
            with open(HALTE, encoding="utf-8") as f:
                halte = json.load(f)["features"]
            _isi.update(tempat=tempat, halte=halte, rute=Bergiliran(Actor(GRAF)))
    return _isi


def cari_tempat(teks):
    """Calon tempat yang cocok, terbaik dulu."""
    # Sebutan yang pernah dipilih pengguna lewat tombol "maksud Anda".
    pilihan = belajar.sebutan().get(belajar.kunci(teks))
    if pilihan:
        return [(pilihan["nama"], "sebutan", pilihan["lat"], pilihan["lon"], set(kata(pilihan["nama"])))]
    q = set(kata(teks))
    khas = q - UMUM or q
    if not khas:
        return []
    cocok = [t for t in data()["tempat"] if khas <= t[4]]
    if {"rumah", "sakit"} <= q:
        cocok = [t for t in cocok if t[1] == "hospital"] or cocok
    if "stasiun" in q:
        cocok = [t for t in cocok if t[1] in ("station", "halt")] or cocok
    # Makin banyak kata pertanyaan yang cocok dan makin sedikit kata tambahan, makin baik.
    return sorted(cocok, key=lambda t: (-len(q & t[4]), len(t[4] - q), t[0]))


def jalan_kaki(asal, halte):
    lon, lat = halte["geometry"]["coordinates"]
    r = data()["rute"].route({
        "locations": [{"lat": asal[0], "lon": asal[1]}, {"lat": lat, "lon": lon}],
        "costing": "pedestrian",
    })["trip"]["summary"]
    p = halte["properties"]
    return {"halte": p["nama"], "rute": p["rute"], "jenis": ", ".join(p["layanan"]),
            "jarak_jalan_kaki_meter": round(r["length"] * 1000 / 10) * 10,
            "waktu_jalan_kaki_menit": max(1, round(r["time"] / 60)),
            "_titik": [lon, lat]}


def terdekat(asal, halte, calon):
    dekat = sorted(halte, key=lambda h: meter(asal, h["geometry"]["coordinates"][::-1]))[:calon]
    hasil = []
    for h in dekat:
        try:
            hasil.append(jalan_kaki(asal, h))
        except RuntimeError:  # tidak ada jalur ke halte ini
            continue
    return sorted(hasil, key=lambda x: x["jarak_jalan_kaki_meter"])


def halte_terdekat(tempat=""):
    calon = cari_tempat(tempat)
    if not calon:
        return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": tempat}
    nama, jenis, lat, lon, _ = calon[0]
    asal = (lat, lon)
    semua = data()["halte"]

    daftar, sudah = [], set()
    for h in terdekat(asal, semua, 12):
        if h["halte"] not in sudah:  # dua arah dengan nama sama cukup sekali
            sudah.add(h["halte"])
            daftar.append(h)
    daftar = daftar[:3]
    brt = terdekat(asal, [h for h in semua if "BRT" in h["properties"]["layanan"]], 6)[:1]

    lain = sorted({t[0] for t in calon[1:] if meter(asal, (t[2], t[3])) > 800 and t[1] == jenis})[:4]
    peta = {"tempat": [lon, lat], "halte": [h.pop("_titik") for h in daftar]}
    for h in brt:
        peta["halte"].append(h.pop("_titik"))

    hasil = {
        "tempat": nama,
        "halte_terdekat": daftar,
        "halte_BRT_terdekat": brt[0] if brt else None,
        "catatan": "Diukur dari titik tengah lokasi di OpenStreetMap, bukan dari pintu masuk.",
        "peta": peta,
    }
    if lain:
        hasil["tempat_lain_bernama_mirip"] = lain
    return hasil
