"""Ubah GTFS menjadi pola rute yang dipakai app/rute.py.

Pakai: python pola.py  (dari folder proyek; hanya pustaka bawaan)
Keluaran: data/hasil/pola.json
"""

import csv
import io
import json
import math
import zipfile
from collections import defaultdict
from pathlib import Path

SUMBER = "data/gtfs/transjakarta_gtfs.zip"
HARI = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def detik(teks):
    j, m, s = map(int, teks.split(":"))
    return j * 3600 + m * 60 + s


def meter(lat1, lon1, lat2, lon2):
    x = math.radians(lon2 - lon1) * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(x, math.radians(lat2 - lat1)) * 6_371_000


def cocokkan(garis, titik):
    """Indeks titik garis terdekat untuk tiap halte, selalu bergerak maju."""
    hasil, mulai = [], 0
    for lat, lon in titik:
        terbaik, pilih = float("inf"), mulai
        for i in range(mulai, len(garis)):
            d = meter(lat, lon, garis[i][1], garis[i][0])
            if d < terbaik:
                terbaik, pilih = d, i
            elif terbaik < 60 and d > terbaik + 150:
                break  # sudah melewati halte; jangan lompat ke lintasan balik
        hasil.append(pilih)
        mulai = pilih
    return hasil


def main():
    with zipfile.ZipFile(SUMBER) as z:
        def baca(nama):
            with z.open(nama) as f:
                yield from csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig", newline=""))

        halte = {h["stop_id"]: [float(h["stop_lat"]), float(h["stop_lon"]), h["stop_name"].strip(),
                                h.get("parent_station", "")]
                 for h in baca("stops.txt") if h.get("location_type", "") in ("", "0")}
        rute = {r["route_id"]: r for r in baca("routes.txt")}
        kalender = {k["service_id"]: [k["start_date"], k["end_date"], [int(k[h]) for h in HARI]]
                    for k in baca("calendar.txt")}

        harga = {t["fare_id"]: int(float(t["price"])) for t in baca("fare_attributes.txt")}
        tarif = {a["route_id"]: harga[a["fare_id"]] for a in baca("fare_rules.txt") if a["fare_id"] in harga}
        jadwal = defaultdict(list)
        for f in baca("frequencies.txt"):
            jadwal[f["trip_id"]].append((detik(f["start_time"]), detik(f["end_time"]), int(f["headway_secs"])))

        waktu = defaultdict(list)
        for s in baca("stop_times.txt"):
            waktu[s["trip_id"]].append((int(s["stop_sequence"]), s["stop_id"], detik(s["arrival_time"])))
        bentuk = defaultdict(list)
        for p in baca("shapes.txt"):
            bentuk[p["shape_id"]].append((int(p["shape_pt_sequence"]),
                                          round(float(p["shape_pt_lon"]), 5), round(float(p["shape_pt_lat"]), 5)))

        pola = {}
        for t in baca("trips.txt"):
            urut = sorted(waktu.get(t["trip_id"], ()))
            urut = [u for u in urut if u[1] in halte]
            if len(urut) < 2:
                continue
            ids = tuple(u[1] for u in urut)
            kunci = (t["route_id"], ids)
            if kunci not in pola:
                r = rute[t["route_id"]]
                garis = [[lon, lat] for _, lon, lat in sorted(bentuk.get(t.get("shape_id", ""), ()))]
                if not garis:
                    garis = [[halte[i][1], halte[i][0]] for i in ids]
                pola[kunci] = {
                    "rute": r.get("route_short_name") or r["route_id"],
                    "jenis": r.get("route_desc") or "Lainnya",
                    "nama": r.get("route_long_name", "").strip(),
                    "tarif": tarif.get(t["route_id"]),
                    "arah": t.get("direction_id", ""),
                    "jam": [],
                    "halte": list(ids),
                    "menit": [round((u[2] - urut[0][2]) / 60, 1) for u in urut],
                    "garis": garis,
                    "indeks": cocokkan(garis, [halte[i][:2] for i in ids]),
                    "hari": [],
                }
            hari = kalender.get(t["service_id"])
            if hari and hari not in pola[kunci]["hari"]:
                pola[kunci]["hari"].append(hari)
            if hari:
                pola[kunci]["jam"] += [[hari, *j] for j in jadwal.get(t["trip_id"], ())]

    dipakai = {i for p in pola.values() for i in p["halte"]}
    isi = {"halte": {i: halte[i] for i in sorted(dipakai)}, "pola": list(pola.values())}
    tujuan = Path("data/hasil/pola.json")
    tujuan.write_text(json.dumps(isi, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"pola rute : {len(pola)}")
    print(f"halte     : {len(dipakai):,}")
    print(f"waktu mundur di pola: {sum(1 for p in pola.values() if p['menit'] != sorted(p['menit']))}")


if __name__ == "__main__":
    main()
