"""Pertanyaan lazim di luar pencarian rute: isi satu rute, rute di satu halte, dan tarif.

Semua dibaca dari GTFS (lewat data/hasil/pola.json).
"""

import json
import os
import re
from datetime import datetime, timedelta, timezone

import belajar
import terdekat
from rute import berlaku_hari_ini, cari_lokasi, data
from terdekat import UMUM, kata, meter

WILAYAH = os.environ.get("WILAYAH_JSON", "/hasil/wilayah.json")
RADIUS_TEMPAT = 500  # meter garis lurus, kalau yang disebut bukan nama kelurahan atau kecamatan

_wilayah = []


def wilayah():
    if not _wilayah:
        with open(WILAYAH, encoding="utf-8") as f:
            _wilayah.extend(json.load(f))
    return _wilayah


def cari_wilayah(teks):
    """(wilayah yang namanya persis, nama lain yang mirip). Kelurahan didahulukan dari kecamatan."""
    q = [k for k in kata(teks) if k not in {"kelurahan", "kecamatan", "daerah", "wilayah", "kawasan", "di"}]
    if not q:
        return None, []
    urut = sorted(wilayah(), key=lambda w: w["tingkat"] != "kelurahan")
    if "kecamatan" in kata(teks):
        urut.reverse()
    persis = next((w for w in urut if kata(w["nama"]) == q), None)
    mirip = sorted({w["nama"] for w in urut if set(q) <= set(kata(w["nama"])) and kata(w["nama"]) != q})
    return persis, mirip


def hari_ini():
    return datetime.now(timezone(timedelta(hours=7)))


def rupiah(n):
    if n is None:
        return "tidak tercantum"
    return "gratis" if n == 0 else "Rp" + f"{n:,}".replace(",", ".")


def kunci_rute(teks):
    teks = re.sub(r"\b(KORIDOR|RUTE|BUS|TRANSJAKARTA|TJ|MIKROTRANS|JAKLINGKO)\b", " ", str(teks).upper())
    return re.sub(r"[^A-Z0-9]", "", teks)


def jam_hari_ini(pola, hari):
    """[(mulai, akhir, jarak antarbus)] yang berlaku hari ini, dalam detik."""
    tanggal = hari.strftime("%Y%m%d")
    return [(a, b, h) for (mulai, akhir, pakai), a, b, h in pola["jam"]
            if mulai <= tanggal <= akhir and pakai[hari.weekday()]]


def teks_jam(mulai, akhir):
    if akhir - mulai >= 86000:
        return "24 jam"
    ubah = lambda d: f"{d // 3600 % 24:02d}.{d % 3600 // 60:02d}"
    return f"{ubah(mulai)}–{ubah(akhir)}"


def info_rute(rute=""):
    d = data()
    cari = kunci_rute(rute)
    milik = [p for p in d["pola"] if cari and kunci_rute(p["rute"]) == cari]
    if not milik:
        return {"galat": "rute tidak ditemukan", "dicari": rute}
    hari = hari_ini()
    aktif = [p for p in milik if berlaku_hari_ini(p, hari)]
    dasar = {"rute": milik[0]["rute"], "nama": milik[0]["nama"], "jenis": milik[0]["jenis"],
             "tarif": rupiah(milik[0]["tarif"])}
    if not aktif:
        teks = f"Rute {dasar['rute']} ({dasar['nama']}) tidak beroperasi hari ini menurut jadwal."
        return {**dasar, "arah": [], "jam": "tidak beroperasi hari ini", "teks": teks}

    jam = [j for p in aktif for j in jam_hari_ini(p, hari)]
    dasar["jam"] = teks_jam(min(j[0] for j in jam), max(j[1] for j in jam)) if jam else "tidak tercantum"

    # Pola utama tiap arah: yang busnya paling sering, lalu yang haltenya paling banyak.
    urut = lambda p: (min((j[2] for j in jam_hari_ini(p, hari)), default=10**9), -len(p["halte"]))
    arah, peta = [], []
    for kode in sorted({p["arah"] for p in aktif}):
        utama = min((p for p in aktif if p["arah"] == kode), key=urut)
        nama = [d["halte"][h][2] for h in utama["halte"]]
        jarak = [j[2] for j in jam_hari_ini(utama, hari)]
        arah.append({"dari": nama[0], "ke": nama[-1], "halte": nama,
                     "menit_antarbus": round(min(jarak) / 60) if jarak else None})
        peta.append(utama["garis"])

    bagian = [f"Rute {dasar['rute']} ({dasar['nama']}), {dasar['jenis']}.",
              f"Beroperasi {dasar['jam']} hari ini, tarif {dasar['tarif']}."]
    for a in arah:
        sela = f", jadwal tersering tiap ±{a['menit_antarbus']} menit" if a["menit_antarbus"] else ""
        bagian.append(f"{a['dari']} → {a['ke']}: {len(a['halte'])} halte{sela}.")
    bagian.append("Daftar halte ada di kotak hasil.")
    catatan = ("Dari data GTFS; rute pendek atau variasi jam tertentu tidak ditampilkan, "
               "dan tarif khusus tidak tercantum.")
    return {**dasar, "arah": arah, "catatan": catatan, "teks": "\n".join(bagian), "peta": {"garis": peta}}


BERNOMOR = re.compile(r"\b(SD|SDN|SMP|SMPN|SMA|SMAN|SMK|SMKN|MI|MIN|MTS|MTSN|MA|MAN|TK|Negeri|RW|RT|Blok|No\.?|"
                      r"Gg\.?|Gang|Kav\.?|Unit|Tower|Cluster|Komplek)$", re.IGNORECASE)


def nama_dasar(nama):
    """"Blok M Jalur 3", "Harmoni Arah Utara", "Velodrome 2" adalah peron dari halte yang sama."""
    nama = re.sub(r"(\s+(Jalur\s+\d+|Arah\s+\w+))+$", "", nama).strip()
    m = re.match(r"^(.*\S)\s+\d+$", nama)
    # "SMPN 28", "Blok 3", "RW 05": angkanya bagian dari nama, bukan nomor peron.
    return m[1] if m and not BERNOMOR.search(m[1]) else nama


def info_halte(halte=""):
    d = data()
    pilihan = belajar.sebutan().get(belajar.kunci(halte))
    if pilihan:
        halte = pilihan["nama"].removeprefix("halte ")
    q = set(kata(halte))
    khas = q - UMUM - {"halte", "dari", "di"} or q
    hari = hari_ini()
    per_nama = {}
    for h, v in d["halte"].items():
        if not khas or not khas <= set(kata(v[2])):
            continue
        isi = per_nama.setdefault(nama_dasar(v[2]), {"rute": {}, "titik": []})
        isi["titik"].append([v[1], v[0]])
        for p, _ in d["lewat"].get(h, ()):
            pola = d["pola"][p]
            if berlaku_hari_ini(pola, hari):
                isi["rute"][pola["rute"]] = f"{pola['nama']} ({pola['jenis']})"
    if not per_nama:
        return {"galat": "halte tidak ditemukan", "dicari": halte}
    # Nama yang persis didahulukan, lalu halte BRT, lalu yang rutenya paling banyak.
    pilih = sorted(per_nama.items(), key=lambda x: (
        set(kata(x[0])) - {"halte"} != khas,
        not any("(BRT)" in n for n in x[1]["rute"].values()),
        -len(x[1]["rute"]), x[0]))[:4]
    daftar = [{"halte": n, "rute": [{"rute": r, "nama": k} for r, k in sorted(v["rute"].items())]}
              for n, v in pilih]
    bagian = [f"Halte {x['halte']} dilewati: {', '.join(r['rute'] for r in x['rute']) or 'tidak ada rute hari ini'}."
              for x in daftar]
    if len(per_nama) > len(pilih):
        bagian.append(f"Ada {len(per_nama) - len(pilih)} halte lain bernama mirip.")
    return {"halte": daftar, "teks": "\n".join(bagian), "peta": {"titik": [t for _, v in pilih for t in v["titik"]]}}


def halte_sekitar(tempat=""):
    """Semua halte di satu kelurahan atau kecamatan; untuk tempat lain, yang dekat dari titiknya."""
    titik = {h["properties"]["id"]: h for h in terdekat.data()["halte"]}
    pilihan = belajar.sebutan().get(belajar.kunci(tempat))
    w, mirip = (None, []) if pilihan else cari_wilayah(tempat)
    garis = []
    if w:
        judul = f"{w['tingkat']} {w['nama']} ({w['induk']})"
        isi, garis = [titik[i] for i in w["halte"] if i in titik], w["garis"]
    else:
        lokasi = cari_lokasi(tempat)
        if not lokasi:
            return {"galat": "tempat tidak ditemukan di OpenStreetMap", "dicari": tempat}
        nama, asal = lokasi
        judul = f"sekitar {nama} (radius {RADIUS_TEMPAT} m)"
        isi = [h for h in titik.values()
               if meter(asal, h["geometry"]["coordinates"][::-1]) <= RADIUS_TEMPAT]

    per_nama = {}
    for h in isi:
        p = h["properties"]
        x = per_nama.setdefault(nama_dasar(p["nama"]), {"rute": set(), "brt": False})
        x["rute"].update(r.strip() for r in p["rute"].split(","))
        x["brt"] = x["brt"] or "BRT" in p["layanan"]
    daftar = [{"halte": n, "brt": x["brt"], "rute": ", ".join(sorted(x["rute"]))}
              for n, x in sorted(per_nama.items(), key=lambda v: (not v[1]["brt"], v[0]))]

    brt_rute = {r["rute"] for r in data()["pola"] if r["jenis"] == "BRT"}
    rute = sorted({r for x in per_nama.values() for r in x["rute"]}, key=lambda r: (r not in brt_rute, len(r), r))

    # Jawaban di chat cukup ringkas; daftarnya sudah ada di kotak hasil dan peta.
    teks = (f"Di {judul} ada {len(daftar)} halte, dilewati {len(rute)} rute." if daftar
            else f"Tidak ada halte di {judul}.")
    if w and w["tingkat"] == "kelurahan" and any(
            x["tingkat"] == "kecamatan" and x["nama"] == w["nama"] for x in wilayah()):
        teks += f" Untuk seluruh kecamatan, tanyakan “halte di kecamatan {w['nama']}”."
    if mirip:
        teks += f" Ada juga {', '.join(mirip[:2])}{' dan lainnya' if len(mirip) > 2 else ''}; sebut lengkap kalau itu maksud Anda."

    titik_peta = [{"ll": h["geometry"]["coordinates"], "nama": h["properties"]["nama"],
                   "rute": h["properties"]["rute"], "brt": "BRT" in h["properties"]["layanan"]} for h in isi]
    return {"judul": judul, "halte": daftar, "rute": [{"rute": r, "brt": r in brt_rute} for r in rute],
            "teks": teks, "peta": {"garis": garis, "titik": titik_peta}}


def tarif():
    per_jenis = {}
    for p in data()["pola"]:
        per_jenis.setdefault(p["jenis"], {}).setdefault(p["tarif"], set()).add(p["rute"])
    daftar = []
    for jenis, harga in sorted(per_jenis.items()):
        umum = max(harga, key=lambda h: len(harga[h]))
        lain = [f"{', '.join(sorted(rute))}: {rupiah(h)}" for h, rute in harga.items() if h != umum]
        daftar.append({"jenis": jenis, "tarif": rupiah(umum), "kecuali": "; ".join(lain)})
    bagian = ["Tarif Transjakarta menurut data GTFS:"]
    bagian += [f"- {x['jenis']}: {x['tarif']}" + (f" (kecuali {x['kecuali']})" if x["kecuali"] else "")
               for x in daftar]
    catatan = "Tarif khusus jam tertentu atau golongan tertentu tidak tercantum di data ini."
    bagian.append(catatan)
    return {"tarif": daftar, "catatan": catatan, "teks": "\n".join(bagian)}
