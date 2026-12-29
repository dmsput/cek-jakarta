"""Simpang berlampu lalu lintas di Jakarta daratan, dari OpenStreetMap.

Pakai: python scripts/lampu.py  (dari folder proyek; butuh geopandas, pyogrio, shapely)
Keluaran: web/data/lampu.geojson (satu titik per kelompok lampu)

Hanya lokasi: tidak ada warna, jadwal, atau hitung mundur. Angkanya batas bawah,
karena lampu yang belum dipetakan di OpenStreetMap tidak terhitung.
"""

import json
import re
from pathlib import Path

import geopandas as gpd
import pyogrio
import shapely

from penduduk import batas

SUMBER = "data/osm/jabodetabek.osm.pbf"
TUJUAN = Path("web/data/lampu.geojson")
GABUNG = 50  # meter: titik lampu sedekat ini dianggap satu simpang
JALAN = 30  # meter: jalan bernama sedekat ini dipakai sebagai sebutan


def main():
    kota, _ = batas()
    luas = kota.union_all()

    # Lampu penyeberangan (highway=crossing) tidak dihitung: yang dicari lampu untuk kendaraan.
    titik = pyogrio.read_dataframe(SUMBER, layer="points", where="highway LIKE '%traffic_signals%'")
    titik = titik[~titik.other_tags.fillna("").str.contains("pedestrian_crossing")]
    titik = titik[shapely.contains(luas, titik.geometry.values)].to_crs(32748).reset_index(drop=True)

    jalan = pyogrio.read_dataframe(SUMBER, layer="lines", columns=["name"],
                                   where="highway NOT IN ('motorway', 'motorway_link', 'busway') AND name IS NOT NULL "
                                         "AND name NOT LIKE '%Busway%'", bbox=tuple(luas.bounds))
    jalan = jalan.to_crs(32748)

    gabungan = gpd.GeoSeries([titik.buffer(GABUNG / 2).union_all()], crs=32748).explode(index_parts=False)
    kelompok = []
    for bidang in gabungan:
        isi = titik[titik.within(bidang)]
        dekat = isi.buffer(JALAN).union_all()
        nama = jalan.iloc[jalan.sindex.query(dekat, predicate="intersects")].name
        # "Jalan Jenderal Sudirman" dan potongannya muncul berkali-kali; yang tersering didahulukan.
        nama = [re.sub(r"^Jalan\s+", "Jl. ", n) for n in nama.value_counts().index[:3]]
        kelompok.append((isi.geometry.union_all().centroid, len(isi), nama))

    pusat = gpd.GeoSeries([k[0] for k in kelompok], crs=32748).to_crs(4326)
    fitur = [{"type": "Feature",
              "properties": {"nama": " / ".join(nama) or "Simpang tanpa nama jalan",
                             "ket": f"Lampu lalu lintas · {n} titik di OpenStreetMap"},
              "geometry": {"type": "Point", "coordinates": [round(p.x, 6), round(p.y, 6)]}}
             for p, (_, n, nama) in zip(pusat, kelompok)]
    fitur.sort(key=lambda f: f["properties"]["nama"])
    TUJUAN.parent.mkdir(parents=True, exist_ok=True)
    TUJUAN.write_text(json.dumps({"type": "FeatureCollection", "features": fitur}, ensure_ascii=False,
                                 separators=(",", ":")), encoding="utf-8")
    print(f"{len(titik)} titik lampu -> {len(fitur)} simpang, {TUJUAN.stat().st_size / 1000:.0f} KB -> {TUJUAN}")


if __name__ == "__main__":
    main()
