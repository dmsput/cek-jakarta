"""Halte di tiap kelurahan dan kecamatan Jakarta daratan, untuk "halte sekitar X apa saja".

Pakai: python wilayah.py  (dari folder proyek; butuh geopandas dan pyogrio)
Keluaran: data/hasil/wilayah.json berisi [{nama, tingkat, induk, garis, halte: [id]}]
"""

import json
from pathlib import Path

import geopandas as gpd

from penduduk import batas

SUMBER = "data/osm/jabodetabek.osm.pbf"
# Halte di jalan batas wilayah sering jatuh sedikit di luar garis.
TOLERANSI_METER = 40


def main():
    b = gpd.read_file(SUMBER, layer="multipolygons", where="boundary = 'administrative'")
    kota, kec = batas()
    kel = b[(b.admin_level == "7") & b.name.notna()][["name", "geometry"]].copy()
    kel = kel[kel.representative_point().within(kota.union_all())].reset_index(drop=True)

    halte = gpd.read_file("web/data/halte.geojson").to_crs(32748)
    titik_kec = gpd.GeoSeries(kec.geometry, crs=4326)
    hasil = []
    for tingkat, daftar in (("kelurahan", kel), ("kecamatan", kec)):
        luas = gpd.GeoSeries(daftar.geometry.values, crs=4326)
        luas_meter = luas.to_crs(32748)
        for nama, asli, meter in zip(daftar["name"], luas, luas_meter):
            dalam = halte[halte.within(meter.buffer(TOLERANSI_METER))]
            if tingkat == "kelurahan":
                pusat = asli.representative_point()
                induk = next((r["name"] for _, r in kec.iterrows() if r.geometry.contains(pusat)), "")
            else:
                induk = next(r["kota"] for _, r in kec.iterrows() if r["name"] == nama)
            tepi = asli.simplify(0.0001).boundary
            bagian = getattr(tepi, "geoms", [tepi])
            hasil.append({"nama": nama, "tingkat": tingkat, "induk": induk,
                          "garis": [[[round(x, 5), round(y, 5)] for x, y in g.coords] for g in bagian],
                          "halte": list(dalam["id"])})

    tujuan = Path("data/hasil/wilayah.json")
    tujuan.write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    kelurahan = [w for w in hasil if w["tingkat"] == "kelurahan"]
    print(f"kelurahan : {len(kelurahan)} (tanpa halte: {sum(1 for w in kelurahan if not w['halte'])})")
    print(f"kecamatan : {len(hasil) - len(kelurahan)}")
    contoh = next(w for w in kelurahan if w["nama"] == "Cipinang")
    print(f"Cipinang  : kecamatan {contoh['induk']}, {len(contoh['halte'])} titik halte")


if __name__ == "__main__":
    main()
