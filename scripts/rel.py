"""Stasiun MRT, LRT, KRL, dan kereta di Jakarta daratan, dari OpenStreetMap.

Pakai: python rel.py  (dari folder proyek; butuh geopandas, pyogrio, shapely)
Keluaran: data/hasil/stasiun.json berisi [{nama, jenis, lat, lon}]
"""

import collections
import json
import re
from pathlib import Path

import pyogrio
import shapely

from penduduk import batas

SUMBER = "data/osm/jabodetabek.osm.pbf"
PASANGAN = re.compile(r'"((?:[^"\\]|\\.)*)"=>"((?:[^"\\]|\\.)*)"')
BUKAN_PENUMPANG = {"Jakarta Gudang"}


def jenis(nama, t):
    jaringan = t.get("network", "")
    if "MRT" in jaringan or t.get("station") == "subway":
        return "MRT"
    if "LRT Jakarta" in jaringan:
        return "LRT Jakarta"
    if "Jabodebek" in jaringan:
        return "LRT Jabodebek"
    if t.get("station") == "light_rail":
        return "LRT"
    if "Whoosh" in jaringan:
        return "Kereta cepat Whoosh"
    # Gambir dilewati KRL tanpa berhenti.
    return "KA jarak jauh" if nama == "Gambir" else "KRL"


def main():
    kota, _ = batas()
    luas = kota.union_all()
    hasil = {}
    for lapisan in ("points", "multipolygons"):
        df = pyogrio.read_dataframe(SUMBER, layer=lapisan, where="name IS NOT NULL AND other_tags LIKE '%railway%'")
        titik = shapely.point_on_surface(df.geometry.values)
        for nama, tag, p in zip(df["name"], df["other_tags"], titik):
            t = dict(PASANGAN.findall(tag))
            if t.get("railway") not in ("station", "halt") or nama in BUKAN_PENUMPANG or not luas.contains(p):
                continue
            nama = re.sub(r"^Stasiun\s+", "", nama)
            j = jenis(nama, t)
            hasil.setdefault((nama, j), {"nama": nama, "jenis": j, "lat": round(p.y, 6), "lon": round(p.x, 6)})

    daftar = sorted(hasil.values(), key=lambda s: (s["jenis"], s["nama"]))
    Path("data/hasil/stasiun.json").write_text(json.dumps(daftar, ensure_ascii=False), encoding="utf-8")
    for j, n in sorted(collections.Counter(s["jenis"] for s in daftar).items()):
        print(f"{j:22s} {n:3d} : {', '.join(s['nama'] for s in daftar if s['jenis'] == j)}")


if __name__ == "__main__":
    main()
