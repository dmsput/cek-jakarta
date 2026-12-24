"""Ubah zip GTFS menjadi GeoJSON halte, beserta rute yang melayaninya.

Pakai: python halte.py <gtfs.zip> <keluaran.geojson>
Hanya memakai pustaka bawaan Python.
"""

import csv
import io
import json
import sys
import zipfile
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path


def baca(arsip, nama):
    """Baris-baris sebuah berkas GTFS; kosong kalau berkasnya tidak ada."""
    if nama not in arsip.namelist():
        return
    with arsip.open(nama) as f:
        for baris in csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline="")):
            yield {k.strip(): (v or "").strip() for k, v in baris.items() if k}


def tanggal(teks):
    return datetime.strptime(teks, "%Y%m%d").date()


def masa_berlaku(arsip):
    hari = []
    for b in baca(arsip, "calendar.txt"):
        hari += [tanggal(b["start_date"]), tanggal(b["end_date"])]
    hari += [tanggal(b["date"]) for b in baca(arsip, "calendar_dates.txt")]
    return (min(hari), max(hari)) if hari else None


def main(sumber, keluaran):
    with zipfile.ZipFile(sumber) as arsip:
        rute = {
            r["route_id"]: r.get("route_short_name") or r.get("route_long_name") or r["route_id"]
            for r in baca(arsip, "routes.txt")
        }
        # route_desc pada feed Transjakarta berisi jenis layanan (BRT, Mikrotrans, ...).
        jenis = {r["route_id"]: r.get("route_desc") or "Lainnya" for r in baca(arsip, "routes.txt")}
        trip_ke_rute = {t["trip_id"]: t["route_id"] for t in baca(arsip, "trips.txt")}

        rute_per_halte = defaultdict(set)
        jenis_per_halte = defaultdict(set)
        for s in baca(arsip, "stop_times.txt"):
            route_id = trip_ke_rute.get(s["trip_id"])
            if route_id in rute:
                rute_per_halte[s["stop_id"]].add(rute[route_id])
                jenis_per_halte[s["stop_id"]].add(jenis[route_id])

        fitur, tanpa_koordinat, tanpa_layanan = [], 0, 0
        for h in baca(arsip, "stops.txt"):
            # 0 atau kosong = tempat naik penumpang; selain itu stasiun induk, pintu, dst.
            if h.get("location_type", "") not in ("", "0"):
                continue
            try:
                lon, lat = float(h["stop_lon"]), float(h["stop_lat"])
            except (KeyError, ValueError):
                tanpa_koordinat += 1
                continue
            melayani = sorted(rute_per_halte.get(h["stop_id"], ()))
            if not melayani:
                tanpa_layanan += 1
                continue
            fitur.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "id": h["stop_id"],
                    "nama": h.get("stop_name", ""),
                    "rute": ", ".join(melayani),
                    "jumlah_rute": len(melayani),
                    "layanan": sorted(jenis_per_halte[h["stop_id"]]),
                },
            })
        berlaku = masa_berlaku(arsip)

    tujuan = Path(keluaran)
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    tujuan.write_text(
        json.dumps({"type": "FeatureCollection", "features": fitur}, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"halte ditulis      : {len(fitur)}")
    print(f"rute di feed       : {len(rute)}")
    print(f"tanpa koordinat    : {tanpa_koordinat}")
    print(f"tanpa jadwal       : {tanpa_layanan}")
    if berlaku:
        print(f"masa berlaku feed  : {berlaku[0]} s/d {berlaku[1]}")
        if berlaku[1] < date.today():
            print("PERINGATAN: jadwal di feed ini sudah berakhir.")
    else:
        print("PERINGATAN: feed tidak memuat kalender.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
