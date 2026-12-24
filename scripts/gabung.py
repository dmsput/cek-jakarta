"""Gabungkan isochrone per halte menjadi satu area per batas waktu.

Pakai: python gabung.py <isochrone_mentah.geojson> <keluaran.geojson>
Butuh geopandas.
"""

import sys
from pathlib import Path

import geopandas as gpd

UTM_48S = 32748  # proyeksi meter untuk Jakarta, dipakai menghitung luas


def main(sumber, keluaran):
    mentah = gpd.read_file(sumber)
    mentah["geometry"] = mentah.geometry.make_valid()
    gabung = mentah.to_crs(UTM_48S).dissolve(by="menit", as_index=False)[["menit", "geometry"]]
    gabung["luas_km2"] = (gabung.area / 1e6).round(1)
    # Area 15 menit digambar paling dulu supaya 5 menit ada di atas.
    gabung = gabung.sort_values("menit", ascending=False)

    tujuan = Path(keluaran)
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    tujuan.write_text(gabung.to_crs(4326).to_json(drop_id=True), encoding="utf-8")

    for r in gabung.sort_values("menit").itertuples():
        print(f"{r.menit:>2} menit: {r.luas_km2} km2")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
