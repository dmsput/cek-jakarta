"""Unduh artikel Wikipedia bahasa Indonesia tentang Jakarta (CC BY-SA 4.0).

Pakai: python artikel.py
Urutannya: artikel inti, lalu daftar judul dari pohon kategori, lalu sisanya.
Bisa dihentikan kapan saja dan dilanjutkan. Sampai 50 artikel diambil per permintaan, dan
permintaannya pelan sesuai batas Wikimedia. Tabel dan kotak info tidak ikut diambil.

Keluaran di data/pengetahuan/: judul.json dan wikipedia.jsonl
"""

import html
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

API = "https://id.wikipedia.org/w/api.php"
# Nama klien umum; tidak memuat identitas siapa pun.
AGEN = "cek-jakarta-prototipe/0.1 (python urllib)"
FOLDER = Path(__file__).resolve().parent.parent / "data" / "pengetahuan"
DAFTAR = FOLDER / "judul.json"
HASIL = FOLDER / "wikipedia.jsonl"

AKAR = ["Kategori:Daerah Khusus Ibukota Jakarta", "Kategori:Jakarta"]
KEDALAMAN = 4
# Kategori yang isinya bukan tentang Jakartanya sendiri (orang, halaman teknis).
LEWATI = re.compile(
    r"tokoh|orang|alumni|kelahiran|meninggal|pemain|pemeran|atlet|penyanyi|politikus|politisi|"
    r"pengusaha|seniman|penulis|aktor|aktris|model|dosen|guru|pelatih|wasit|anggota|rintisan|templat|"
    r"pengguna|berkas|galeri|halaman|artikel", re.IGNORECASE)
# Halaman inti yang harus ikut walau tidak terjaring kategori.
WAJIB = ["Daerah Khusus Ibukota Jakarta", "Sejarah Jakarta", "Kota Tua Jakarta", "Monumen Nasional",
         "Suku Betawi", "Transjakarta", "Kepulauan Seribu", "Daftar Gubernur Daerah Khusus Ibukota Jakarta",
         "MRT Jakarta", "LRT Jakarta", "KRL Commuter Line Jabodetabek", "Banjir Jakarta"]
MIN_HURUF = 600  # lebih pendek dari ini biasanya cuma rintisan


jeda = [1.0]  # detik antar permintaan; membesar tiap kali server menyuruh menunggu


def minta(**param):
    param.update(format="json", formatversion="2", maxlag="5")
    alamat = API + "?" + urllib.parse.urlencode(param)
    for percobaan in range(12):
        time.sleep(jeda[0])
        try:
            with urllib.request.urlopen(urllib.request.Request(alamat, headers={"User-Agent": AGEN}), timeout=60) as r:
                d = json.load(r)
            if d.get("error", {}).get("code") != "maxlag":
                return d
            time.sleep(5)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            tunggu = max(int(e.headers.get("Retry-After") or 0), 5 * (percobaan + 1))
            jeda[0] = min(jeda[0] * 1.5, 6.5)
            print(f"  diminta menunggu {tunggu} dtk; jeda jadi {jeda[0]:.1f} dtk", flush=True)
            time.sleep(tunggu)
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(5 * (percobaan + 1))
    raise SystemExit("Wikipedia menolak terus; coba lagi nanti (hasil yang sudah ada tersimpan).")


def anggota(kategori):
    lanjut = {}
    while True:
        d = minta(action="query", list="categorymembers", cmtitle=kategori, cmlimit="500",
                  cmtype="page|subcat", **lanjut)
        yield from d.get("query", {}).get("categorymembers", [])
        if "continue" not in d:
            return
        lanjut = d["continue"]


def daftar():
    """Telusuri pohon kategori; keadaannya disimpan berkala supaya bisa dilanjutkan."""
    sementara = FOLDER / "daftar_sementara.json"
    if sementara.exists():
        d = json.loads(sementara.read_text(encoding="utf-8"))
        judul, sudah, antre = d["judul"], set(d["sudah"]), d["antre"]
    else:
        judul, sudah, antre = {t: "wajib" for t in WAJIB}, set(AKAR), [[k, 0] for k in AKAR]
    n = 0
    while antre:
        kategori, dalam = antre[0]
        for a in anggota(kategori):
            if a["ns"] == 0:
                judul.setdefault(a["title"], kategori.removeprefix("Kategori:"))
            elif a["ns"] == 14 and dalam < KEDALAMAN and a["title"] not in sudah and not LEWATI.search(a["title"]):
                sudah.add(a["title"])
                antre.append([a["title"], dalam + 1])
        antre.pop(0)
        n += 1
        if n % 20 == 0 or not antre:
            sementara.write_text(json.dumps({"judul": judul, "sudah": sorted(sudah), "antre": antre},
                                            ensure_ascii=False), encoding="utf-8")
            print(f"  kategori: {n} dibaca, {len(antre)} antre, {len(judul)} judul", flush=True)
    DAFTAR.write_text(json.dumps(judul, ensure_ascii=False, indent=0), encoding="utf-8")
    sementara.unlink(missing_ok=True)
    print(f"daftar selesai: {len(judul)} judul dari {len(sudah)} kategori", flush=True)


def relevan(teks, asal):
    """Artikel harus benar menyebut Jakarta di bagian awalnya."""
    if asal == "wajib":
        return True
    return bool(re.search(r"Jakarta|Batavia|Betawi|Kepulauan Seribu", teks[:1500]))


def buang_bersarang(teks, pola):
    """Hapus templat atau tabel dari yang paling dalam sampai habis."""
    n = 1
    while n:
        teks, n = re.subn(pola, "", teks, flags=re.S)
    return teks


def ganti_tautan(m):
    isi = m[1]
    if re.match(r"\s*(Berkas|File|Gambar|Image|Kategori|Category)\s*:", isi, re.IGNORECASE):
        return ""
    return isi.split("|")[-1]


def bersihkan(wiki):
    """Teks wiki menjadi teks biasa; judul bagian "== ... ==" dipertahankan."""
    w = re.sub(r"<!--.*?-->", "", wiki, flags=re.S)
    w = re.sub(r"<ref[^>]*/>", "", w, flags=re.IGNORECASE)
    w = re.sub(r"<ref[^>]*>.*?</ref>", "", w, flags=re.S | re.IGNORECASE)
    w = re.sub(r"<(gallery|timeline|math|score|imagemap|mapframe|maplink)\b[^>]*>.*?</\1>", "", w,
               flags=re.S | re.IGNORECASE)
    # Beberapa templat membawa angka atau kata yang perlu dipertahankan.
    w = re.sub(r"\{\{(?:convert|konversi)\|([\d.,]+)\|([^|{}]+)[^{}]*\}\}", r"\1 \2", w, flags=re.IGNORECASE)
    w = re.sub(r"\{\{formatnum:([^{}|]+)\}\}", r"\1", w, flags=re.IGNORECASE)
    w = re.sub(r"\{\{lang(?:-\w+)?\|(?:[a-z-]{2,8}\|)?([^{}|]+)\}\}", r"\1", w, flags=re.IGNORECASE)
    w = buang_bersarang(w, r"\{\{(?:(?!\{\{|\}\}).)*\}\}")
    w = buang_bersarang(w, r"\{\|(?:(?!\{\|).)*?\|\}")
    n = 1
    while n:
        w, n = re.subn(r"\[\[([^\[\]]*)\]\]", ganti_tautan, w)
    w = re.sub(r"\[(?:https?:)?//[^\s\]]+\s+([^\]]+)\]", r"\1", w)
    w = re.sub(r"\[(?:https?:)?//[^\]]*\]", "", w)
    w = re.sub(r"<br\s*/?>", " ", w, flags=re.IGNORECASE)
    w = re.sub(r"</?[a-zA-Z][^>]*>", "", w)
    w = re.sub(r"'{2,}|__[A-Z]+__", "", w)
    w = re.sub(r"(?m)^[*#:;]+\s*", "", w)
    w = re.sub(r"[ \t]+", " ", html.unescape(w))
    return re.sub(r"\n\s*\n+", "\n", w).strip()


def ambil_kelompok(judul):
    """Isi sampai 50 halaman dalam satu permintaan (bisa bersambung kalau terlalu besar)."""
    halaman, asal, lanjut = {}, {}, {}
    while True:
        d = minta(action="query", prop="revisions|pageprops|info", rvprop="content|ids", rvslots="main",
                  inprop="url", redirects="1", titles="|".join(judul), **lanjut)
        q = d["query"]
        for kunci in ("normalized", "redirects"):
            for x in q.get(kunci, []):
                asal[x["to"]] = asal.get(x["from"], x["from"])
        for h in q.get("pages", []):
            halaman.setdefault(h["title"], {}).update(h)
        if "continue" not in d:
            return [(asal.get(t, t), h) for t, h in halaman.items()]
        lanjut = d["continue"]


def unduh(judul):
    status = FOLDER / "sudah.txt"
    sudah = set(status.read_text(encoding="utf-8").split("\n")) if status.exists() else set()
    sisa = [t for t in judul if t not in sudah]
    print(f"{len(judul)} judul, {len(sisa)} belum diunduh", flush=True)
    ambil = buang = 0
    with HASIL.open("a", encoding="utf-8") as keluar, status.open("a", encoding="utf-8") as tanda:
        for mulai in range(0, len(sisa), 50):
            kelompok = sisa[mulai:mulai + 50]
            for diminta, p in ambil_kelompok(kelompok):
                revisi = p.get("revisions")
                teks = bersihkan(revisi[0]["slots"]["main"]["content"]) if revisi else ""
                if (not p.get("missing") and "disambiguation" not in p.get("pageprops", {})
                        and len(teks) >= MIN_HURUF and relevan(teks, judul.get(diminta, ""))):
                    keluar.write(json.dumps({"judul": p["title"], "url": p["canonicalurl"], "revisi": p["lastrevid"],
                                             "diambil": date.today().isoformat(), "teks": teks},
                                            ensure_ascii=False) + "\n")
                    ambil += 1
                else:
                    buang += 1
            tanda.write("".join(t + "\n" for t in kelompok))
            keluar.flush()
            tanda.flush()
            if mulai % 500 == 0:
                print(f"  {mulai + len(kelompok)}/{len(sisa)}: diambil {ambil}, dilewati {buang}", flush=True)
    print(f"unduh selesai: diambil {ambil}, dilewati {buang}, berkas {HASIL.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    FOLDER.mkdir(parents=True, exist_ok=True)
    unduh({t: "wajib" for t in WAJIB})
    if not DAFTAR.exists():
        daftar()
    unduh(json.loads(DAFTAR.read_text(encoding="utf-8")))
