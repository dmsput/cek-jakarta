"""Lapisan untuk versi publik (UMUM=1): titik dari OpenStreetMap, penjelasan dari Wikipedia atau Wikidata.

Pengganti lapisan Jakarta Satu, yang syaratnya melarang penyalinan. Lisensi: OpenStreetMap ODbL,
Wikipedia CC BY-SA 4.0, Wikidata CC0. Bukan daftar resmi cagar budaya atau destinasi.

Pakai: python scripts/publik.py  (dari folder proyek)
Keluaran: web/data/publik/cagar_budaya.geojson dan wisata.geojson (tidak ikut git)
"""

import json
import re
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

import pyogrio

from penduduk import batas

SUMBER = "data/osm/jabodetabek.osm.pbf"
ARTIKEL = Path("data/pengetahuan/wikipedia.jsonl")
TUJUAN = Path("web/data/publik")
API_WIKI = "https://id.wikipedia.org/w/api.php"
API_DATA = "https://www.wikidata.org/w/api.php"

SEJARAH = {"monument": "monumen", "memorial": "tugu peringatan", "building": "bangunan bersejarah",
           "castle": "benteng", "fort": "benteng", "manor": "rumah tua", "tomb": "makam", "ship": "kapal",
           "ruins": "reruntuhan", "tower": "menara", "boundary_stone": "tugu batas", "city_gate": "gerbang",
           "church": "bangunan ibadah", "mosque": "bangunan ibadah", "temple": "bangunan ibadah",
           "archaeological_site": "situs", "yes": "bangunan bersejarah"}
# Nilai "jenis" dipakai lapisan.py untuk menyaring ("wisata religi", "wisata keluarga", dan seterusnya).
WISATA = {"museum": "museum, sejarah, budaya", "gallery": "galeri, budaya", "theme_park": "rekreasi keluarga",
          "zoo": "kebun binatang, keluarga", "aquarium": "akuarium, keluarga", "viewpoint": "titik pandang",
          "attraction": "atraksi"}
# Jenis tempat yang hanya dimasukkan kalau cukup dikenal (punya artikel Wikipedia atau butir Wikidata).
TERKENAL = {("amenity", "place_of_worship"): "religi", ("amenity", "theatre"): "budaya",
            ("amenity", "arts_centre"): "budaya", ("amenity", "marketplace"): "belanja",
            ("shop", "mall"): "belanja mall", ("leisure", "park"): "taman, alam",
            ("leisure", "nature_reserve"): "alam", ("leisure", "stadium"): "olahraga"}


def kunci(teks):
    return " ".join(re.findall(r"[a-z0-9]+", str(teks).lower()))


def ringkas(teks, maks=280):
    """Kalimat-kalimat awal paragraf pertama, paling panjang sekian huruf."""
    awal = " ".join(next((b for b in str(teks).split("\n") if len(b) > 40), str(teks)).split())
    hasil = ""
    for kalimat in re.split(r"(?<=[.!?])\s+(?=[A-Z])", awal):
        if hasil and len(hasil) + len(kalimat) > maks:
            break
        hasil = f"{hasil} {kalimat}".strip()
    return hasil if len(hasil) <= maks + 60 else hasil[:maks].rsplit(" ", 1)[0] + "…"


def minta(alamat, isian):
    r = urllib.request.Request(f"{alamat}?{urllib.parse.urlencode(isian)}",
                               headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
    with urllib.request.urlopen(r, timeout=60) as balas:
        isi = json.load(balas)
    time.sleep(1)  # server bersama: jangan dibanjiri
    return isi


def baca_osm(jakarta):
    """(nama, tag, titik) untuk semua objek bernama di Jakarta."""
    for lapis in ("points", "multipolygons"):
        a = pyogrio.read_dataframe(SUMBER, layer=lapis)
        a = a[a["name"].notna()]
        teks = a["other_tags"].fillna("")
        pakai = teks.str.contains('"heritage"|"historic"|"tourism"|"wikipedia"|"wikidata"')
        for k in ("historic", "tourism"):
            if k in a.columns:
                pakai |= a[k].notna()
        a = a[pakai]
        titik = a.geometry.representative_point()
        dalam = titik.within(jakarta)
        for (_, baris), p in zip(a[dalam].iterrows(), titik[dalam]):
            lain = baris["other_tags"] if isinstance(baris.get("other_tags"), str) else ""
            tag = dict(re.findall(r'"([^"]+)"=>"((?:[^"\\]|\\.)*)"', lain))
            tag.update({k: v for k, v in baris.items() if k != "geometry" and isinstance(v, str)})
            yield " ".join(baris["name"].split()), tag, p


def pilah(nama, tag):
    """[(lapisan, jenis)] untuk satu objek."""
    hasil = []
    sejarah = tag.get("historic")
    if sejarah in SEJARAH or "heritage" in tag:
        hasil.append(("cagar_budaya", SEJARAH.get(sejarah, "bangunan bersejarah")))
    jenis = WISATA.get(tag.get("tourism"))
    if tag.get("leisure") == "water_park":
        jenis = "rekreasi air, keluarga"
    if not jenis and ("wikipedia" in tag or "wikidata" in tag):
        jenis = next((j for (k, v), j in TERKENAL.items() if tag.get(k) == v), None)
    if jenis:
        if sejarah and "sejarah" not in jenis:
            jenis += ", sejarah"
        hasil.append(("wisata", jenis))
    return hasil


def artikel_lokal():
    if not ARTIKEL.exists():
        return {}
    with ARTIKEL.open(encoding="utf-8") as f:
        return {kunci(a["judul"]): a for a in map(json.loads, f)}


def lengkapi(objek):
    """Isi "penjelasan" dan "tautan" untuk objek yang punya artikel atau butir Wikidata."""
    lokal = artikel_lokal()
    butir = sorted({o["tag"]["wikidata"] for o in objek if re.fullmatch(r"Q\d+", o["tag"].get("wikidata", ""))})
    data = {}
    for i in range(0, len(butir), 50):
        isi = minta(API_DATA, {"action": "wbgetentities", "ids": "|".join(butir[i:i + 50]), "format": "json",
                               "props": "sitelinks|descriptions", "sitefilter": "idwiki", "languages": "id"})
        for q, x in isi.get("entities", {}).items():
            data[q] = (x.get("sitelinks", {}).get("idwiki", {}).get("title"),
                       x.get("descriptions", {}).get("id", {}).get("value"))

    for o in objek:
        judul_tag = o["tag"].get("wikipedia", "")
        q = o["tag"].get("wikidata", "")
        judul = judul_tag[3:] if judul_tag.startswith("id:") else data.get(q, (None, None))[0]
        if not judul and " " in o["nama"] and kunci(o["nama"]) in lokal:
            judul = lokal[kunci(o["nama"])]["judul"]
        o["judul"], o["butir"] = judul, q

    perlu = sorted({o["judul"] for o in objek if o["judul"] and kunci(o["judul"]) not in lokal})
    ambil = {}
    for i in range(0, len(perlu), 20):
        isi = minta(API_WIKI, {"action": "query", "prop": "extracts", "exintro": 1, "explaintext": 1,
                               "exlimit": 20, "redirects": 1, "format": "json",
                               "titles": "|".join(perlu[i:i + 20])}).get("query", {})
        hasil = {p["title"]: p.get("extract", "") for p in isi.get("pages", {}).values()}
        ganti = {x["from"]: x["to"] for x in isi.get("normalized", []) + isi.get("redirects", [])}
        for judul in perlu[i:i + 20]:
            akhir = ganti.get(judul, judul)
            akhir = ganti.get(akhir, akhir)
            if hasil.get(akhir):
                ambil[judul] = (akhir, hasil[akhir])

    for o in objek:
        judul, penjelasan, tautan = o["judul"], "", ""
        if judul and kunci(judul) in lokal:
            a = lokal[kunci(judul)]
            penjelasan, tautan = ringkas(a["teks"]), a["url"]
        elif judul in ambil:
            akhir, teks = ambil[judul]
            penjelasan = ringkas(teks)
            tautan = "https://id.wikipedia.org/wiki/" + urllib.parse.quote(akhir.replace(" ", "_"))
        elif data.get(o["butir"], (None, None))[1]:
            penjelasan = data[o["butir"]][1]
            tautan = "https://www.wikidata.org/wiki/" + o["butir"]
        o["penjelasan"], o["tautan"] = penjelasan, tautan


def main():
    kota, kec = batas()
    wilayah = pyogrio.read_dataframe(SUMBER, layer="multipolygons", where="boundary = 'administrative'")
    kel = wilayah[(wilayah.admin_level == "7") & wilayah.name.notna()]

    def di(daftar, p):
        kena = daftar[daftar.geometry.contains(p)]
        return kena.name.iloc[0] if len(kena) else ""

    objek, sudah = [], {}
    for nama, tag, p in baca_osm(kota.union_all()):
        for lapisan, jenis in pilah(nama, tag):
            # Satu tempat sering tercatat dua kali (titik dan bidang).
            lama = sudah.get((lapisan, kunci(nama)))
            if lama and abs(lama["p"].x - p.x) + abs(lama["p"].y - p.y) < 0.004:
                lama["tag"] = {**tag, **lama["tag"]}
                continue
            o = {"lapisan": lapisan, "nama": nama, "jenis": jenis, "tag": tag, "p": p}
            sudah[(lapisan, kunci(nama))] = o
            objek.append(o)
    lengkapi(objek)

    TUJUAN.mkdir(parents=True, exist_ok=True)
    for lapisan in ("cagar_budaya", "wisata"):
        fitur = []
        for o in sorted((o for o in objek if o["lapisan"] == lapisan), key=lambda o: o["nama"]):
            jalan = " ".join(x for x in (o["tag"].get("addr:street"), o["tag"].get("addr:housenumber")) if x)
            isi = {"nama": o["nama"], "jenis": o["jenis"], "alamat": jalan, "kecamatan": di(kec, o["p"]),
                   "kelurahan": di(kel, o["p"]), "penjelasan": o["penjelasan"], "tautan": o["tautan"]}
            fitur.append({"type": "Feature",
                          "properties": {k: v for k, v in isi.items() if v} | {"n": len(fitur)},
                          # MultiPoint: dibaca sama seperti bidang oleh halaman dan layanan.
                          "geometry": {"type": "MultiPoint",
                                       "coordinates": [[round(o["p"].x, 5), round(o["p"].y, 5)]]}})
        berkas = TUJUAN / f"{lapisan}.geojson"
        berkas.write_text(json.dumps({"type": "FeatureCollection", "diambil": date.today().isoformat(),
                                      "sumber": "OpenStreetMap (ODbL), Wikipedia (CC BY-SA 4.0), Wikidata (CC0)",
                                      "features": fitur}, ensure_ascii=False, separators=(",", ":")),
                          encoding="utf-8")
        jelas = sum("penjelasan" in f["properties"] for f in fitur)
        print(f"{lapisan}: {len(fitur)} tempat, {jelas} dengan penjelasan, {berkas.stat().st_size / 1e3:.0f} KB")


if __name__ == "__main__":
    main()
