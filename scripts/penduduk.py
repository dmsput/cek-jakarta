"""Hitung penduduk Jakarta daratan yang terjangkau jalan kaki dari halte.

Pakai: python penduduk.py  (dari folder proyek; butuh geopandas, pyogrio, rasterio)
Masukan : data/osm/jabodetabek.osm.pbf, data/penduduk/*.tif, data/hasil/isochrone_*.geojson
Keluaran: data/hasil/penduduk.json, web/data/kecamatan.geojson
"""

import glob
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pyogrio
import rasterio
from rasterio.features import rasterize
from rasterio.windows import Window, from_bounds

KOTA = ["Jakarta Pusat", "Jakarta Utara", "Jakarta Barat", "Jakarta Selatan", "Jakarta Timur"]
LAYANAN = {"BRT": "data/hasil/isochrone_brt.geojson", "semua": "data/hasil/isochrone_semua.geojson"}
MENIT = (5, 10, 15)


def batas():
    b = pyogrio.read_dataframe(
        "data/osm/jabodetabek.osm.pbf", layer="multipolygons", where="boundary = 'administrative'"
    )
    kota = b[(b.admin_level == "5") & b.name.isin(KOTA)][["name", "geometry"]]
    if sorted(kota.name) != sorted(KOTA):
        raise SystemExit(f"batas kota tidak lengkap: {sorted(kota.name)}")
    kec = b[b.admin_level == "6"][["name", "geometry"]].copy()
    titik = kec.representative_point()
    kec["kota"] = None
    for r in kota.itertuples():
        kec.loc[titik.within(r.geometry), "kota"] = r.name
    return kota, kec.dropna(subset=["kota"]).reset_index(drop=True)


def main():
    kota, kec = batas()
    tif = glob.glob("data/penduduk/*.tif")
    if len(tif) != 1:
        raise SystemExit(f"harus ada tepat satu raster di data/penduduk, ada {len(tif)}")

    with rasterio.open(tif[0]) as src:
        w = from_bounds(*kota.total_bounds, transform=src.transform)
        kolom, deret = int(np.floor(w.col_off)), int(np.floor(w.row_off))
        jendela = Window(kolom, deret,
                         int(np.ceil(w.col_off + w.width)) - kolom,
                         int(np.ceil(w.row_off + w.height)) - deret)
        data = src.read(1, window=jendela)
        transform = src.window_transform(jendela)
        data = np.where((data == src.nodata) | ~np.isfinite(data), 0.0, data).astype("float64")

    def topeng(geom):
        # Sebuah sel dihitung kalau titik tengahnya berada di dalam poligon.
        return rasterize([(g, 1) for g in geom], out_shape=data.shape, transform=transform, fill=0, dtype="uint8") == 1

    daratan = topeng(kota.geometry)
    total = float(data[daratan].sum())
    hasil = {"total": round(total), "kota": {}, "terjangkau": {}}
    for r in kota.itertuples():
        hasil["kota"][r.name] = round(float(data[topeng([r.geometry])].sum()))

    area = {}
    for nama, berkas in LAYANAN.items():
        iso = gpd.read_file(berkas)
        iso["geometry"] = iso.geometry.make_valid()
        hasil["terjangkau"][nama] = {}
        for m in MENIT:
            area[nama, m] = topeng(iso[iso.menit == m].geometry) & daratan
            orang = float(data[area[nama, m]].sum())
            hasil["terjangkau"][nama][str(m)] = {"penduduk": round(orang), "persen": round(100 * orang / total, 1)}

    baris = []
    for r in kec.itertuples():
        sel = topeng([r.geometry])
        orang = float(data[sel].sum())
        nilai = {"nama": r.name, "kota": r.kota, "penduduk": round(orang)}
        for nama in LAYANAN:
            kena = float(data[sel & area[nama, 10]].sum())
            nilai[f"persen_{nama.lower()}"] = round(100 * kena / orang, 1) if orang else 0.0
        nilai["belum_semua"] = round(orang - float(data[sel & area["semua", 10]].sum()))
        baris.append(nilai)

    peta = gpd.GeoDataFrame(baris, geometry=kec.geometry.simplify(0.0002).values, crs=4326)
    Path("web/data").mkdir(parents=True, exist_ok=True)
    isi = json.loads(peta.to_json(drop_id=True))
    isi["ringkasan"] = {"total": hasil["total"], "terjangkau": hasil["terjangkau"]}
    Path("web/data/kecamatan.geojson").write_text(json.dumps(isi), encoding="utf-8")
    hasil["kecamatan"] = baris
    Path("data/hasil/penduduk.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"penduduk Jakarta daratan (WorldPop 2026): {total:,.0f}")
    for k, v in hasil["kota"].items():
        print(f"  {k:16s} {v:>11,}")
    print(f"kecamatan: {len(kec)} | jumlah penduduk kecamatan: {sum(b['penduduk'] for b in baris):,}")
    for nama, per in hasil["terjangkau"].items():
        print(nama, " | ".join(f"{m} mnt {v['persen']}% ({v['penduduk']:,})" for m, v in per.items()))


if __name__ == "__main__":
    main()
