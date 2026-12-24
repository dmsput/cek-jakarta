"""Daftar tempat bernama dari OpenStreetMap, untuk pencarian "halte terdekat dari ...".

Pakai: python tempat.py  (dari folder proyek; butuh pyogrio dan shapely)
Keluaran: data/hasil/tempat.json berisi [nama, jenis, lat, lon]
"""

import json
import re
from pathlib import Path

import pyogrio
import shapely

SUMBER = "data/osm/jabodetabek.osm.pbf"
KUNCI = ("amenity", "shop", "tourism", "leisure", "railway", "office", "healthcare", "historic", "aeroway")
# Benda kecil atau halte itu sendiri, bukan tempat tujuan.
ABAIKAN = {
    "bench", "waste_basket", "waste_disposal", "vending_machine", "atm", "parking_entrance",
    "bicycle_parking", "motorcycle_parking", "drinking_water", "toilets", "post_box",
    "rail", "level_crossing", "signal", "switch", "buffer_stop", "tram_stop",
}
PASANGAN = re.compile(r'"((?:[^"\\]|\\.)*)"=>"((?:[^"\\]|\\.)*)"')


def jenis(baris):
    tag = baris.get("other_tags")  # kosong dibaca pandas sebagai NaN, bukan teks
    lain = dict(PASANGAN.findall(tag)) if isinstance(tag, str) else {}
    for k in KUNCI:
        nilai = baris.get(k) if isinstance(baris.get(k), str) else lain.get(k)
        if nilai:
            return None if nilai in ABAIKAN else nilai
    return None


def main():
    tempat = set()
    for layer in ("points", "multipolygons"):
        df = pyogrio.read_dataframe(SUMBER, layer=layer, where="name IS NOT NULL")
        titik = shapely.point_on_surface(df.geometry.values)
        for baris, p in zip(df.drop(columns="geometry").to_dict("records"), titik):
            j = jenis(baris)
            if j and p is not None:
                tempat.add((baris["name"], j, round(p.y, 6), round(p.x, 6)))

    tujuan = Path("data/hasil/tempat.json")
    tujuan.write_text(json.dumps(sorted(tempat), ensure_ascii=False), encoding="utf-8")
    print(f"tempat ditulis: {len(tempat):,}")
    print(f"rumah sakit   : {sum(1 for t in tempat if t[1] == 'hospital'):,}")


if __name__ == "__main__":
    main()
