"""Isochrone jalan kaki dari setiap titik halte satu jenis layanan.

Dijalankan DI DALAM container Valhalla oleh scripts/hitung_jangkauan.sh.
Pakai: python3 jangkauan.py <halte.geojson> <keluaran.geojson> [jenis layanan | semua]
"""

import json
import math
import sys

from valhalla import Actor

MENIT = (5, 10, 15)
KECEPATAN_KMJ = 5.1  # asumsi kecepatan jalan kaki


def meter(a_lon, a_lat, b_lon, b_lat):
    x = math.radians(b_lon - a_lon) * math.cos(math.radians((a_lat + b_lat) / 2))
    y = math.radians(b_lat - a_lat)
    return math.hypot(x, y) * 6_371_000


def main(sumber, keluaran, jenis="BRT"):
    with open(sumber, encoding="utf-8") as f:
        halte = [h for h in json.load(f)["features"]
                 if jenis == "semua" or jenis in h["properties"]["layanan"]]
    actor = Actor("/graf/valhalla.json")
    fitur, gagal, jauh = [], [], []

    for h in halte:
        lon, lat = h["geometry"]["coordinates"]
        titik = {"lat": lat, "lon": lon}
        nama = h["properties"]["nama"]
        try:
            # Seberapa jauh halte dari jalan yang bisa dilalui pejalan kaki?
            tepi = actor.locate({"locations": [titik], "costing": "pedestrian"})[0]["edges"]
            jarak = min(meter(lon, lat, e["correlated_lon"], e["correlated_lat"]) for e in tepi)
            if jarak > 50:
                jauh.append((round(jarak), nama))
            hasil = actor.isochrone({
                "locations": [titik],
                "costing": "pedestrian",
                "costing_options": {"pedestrian": {"walking_speed": KECEPATAN_KMJ}},
                "contours": [{"time": m} for m in MENIT],
                "polygons": True,
                "generalize": 20,
            })
        except Exception as e:  # satu halte gagal tidak menghentikan yang lain
            gagal.append((nama, str(e)))
            continue
        for p in hasil["features"]:
            fitur.append({
                "type": "Feature",
                "geometry": p["geometry"],
                "properties": {"menit": int(p["properties"]["contour"]), "halte_id": h["properties"]["id"]},
            })

    with open(keluaran, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": fitur}, f)

    print(f"titik {jenis}          : {len(halte)}")
    print(f"poligon ditulis     : {len(fitur)}")
    print(f"gagal               : {len(gagal)}")
    for nama, pesan in gagal[:5]:
        print(f"  - {nama}: {pesan}")
    print(f"> 50 m dari jalan   : {len(jauh)}")
    for jarak, nama in sorted(jauh, reverse=True)[:8]:
        print(f"  - {nama}: {jarak} m")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(*sys.argv[1:4])
