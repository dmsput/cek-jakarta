"""Ruang hijau per kecamatan menurut poligon yang terpetakan di OpenStreetMap.

Pakai: python hijau.py  (dari folder proyek, setelah penduduk.py)
Keluaran: data/hasil/hijau.json (angka per kecamatan) dan web/data/hijau.geojson (untuk peta)

Angkanya batas bawah: lahan hijau yang belum dipetakan tidak terhitung.
"""

import json
from pathlib import Path

import geopandas as gpd

from penduduk import batas

SUMBER = "data/osm/jabodetabek.osm.pbf"
TAMAN = {"park", "garden"}
HIJAU = {
    "leisure": TAMAN | {"nature_reserve", "golf_course"},
    "landuse": {"forest", "grass", "cemetery", "recreation_ground", "meadow", "village_green", "farmland", "orchard"},
    "natural": {"wood", "scrub", "wetland", "grassland"},
}


def main():
    kota, kec = batas()
    a = gpd.read_file(SUMBER, layer="multipolygons")
    pilih = a[a.leisure.isin(HIJAU["leisure"]) | a.landuse.isin(HIJAU["landuse"]) | a.natural.isin(HIJAU["natural"])]
    pilih = pilih[pilih.representative_point().within(kota.union_all())].to_crs(32748)
    pilih = pilih.set_geometry(pilih.geometry.make_valid())
    semua = pilih.geometry.union_all()
    taman = pilih[pilih.leisure.isin(TAMAN)].geometry.union_all()

    penduduk = {k["nama"]: k["penduduk"] for k in
                json.loads(Path("data/hasil/penduduk.json").read_text(encoding="utf-8"))["kecamatan"]}
    baris = []
    for nama, induk, geom in zip(kec["name"], kec["kota"], kec.to_crs(32748).geometry):
        hijau = semua.intersection(geom).area
        orang = penduduk.get(nama, 0)
        baris.append({"nama": nama, "kota": induk, "luas_ha": round(geom.area / 1e4),
                      "hijau_ha": round(hijau / 1e4, 1), "taman_ha": round(taman.intersection(geom).area / 1e4, 1),
                      "persen": round(100 * hijau / geom.area, 1), "penduduk": orang,
                      "m2_per_orang": round(hijau / orang, 1) if orang else None})
    Path("data/hasil/hijau.json").write_text(json.dumps(baris, ensure_ascii=False), encoding="utf-8")

    bagian = gpd.GeoSeries([semua], crs=32748).explode(index_parts=False)
    bagian = bagian[bagian.area >= 500].simplify(4).to_crs(4326)
    isi = json.loads(gpd.GeoDataFrame(geometry=bagian.values, crs=4326).to_json(drop_id=True))
    for f in isi["features"]:
        f["geometry"]["coordinates"] = [[[round(x, 5), round(y, 5)] for x, y in c] for c in f["geometry"]["coordinates"]]
    peta = Path("web/data/hijau.geojson")
    peta.write_text(json.dumps(isi, separators=(",", ":")), encoding="utf-8")

    total = sum(b["hijau_ha"] for b in baris)
    print(f"ruang hijau terpetakan: {total:,.0f} ha ({100 * total / sum(b['luas_ha'] for b in baris):.1f}% daratan)")
    urut = sorted(baris, key=lambda b: b["persen"])
    print("paling sedikit:", ", ".join(f"{b['nama']} {b['persen']}%" for b in urut[:5]))
    print("paling banyak :", ", ".join(f"{b['nama']} {b['persen']}%" for b in urut[-5:]))
    print(f"peta: {len(isi['features'])} poligon, {peta.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
