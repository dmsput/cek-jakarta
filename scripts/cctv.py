"""Ambil daftar CCTV dari repo jakarta-traffic-webgis (lisensi MIT) untuk panel CCTV.

Pakai: python cctv.py                      (ambil dari GitHub)
       python cctv.py path\\ke\\stations.js   (dari salinan lokal)
Keluaran: web/data/cctv.json

stations.js dibaca sebagai teks, tidak dijalankan.
"""

import json
import re
import sys
import urllib.request
from pathlib import Path

SUMBER = "https://raw.githubusercontent.com/dmsput/jakarta-traffic-webgis/main/data/stations.js"
HASIL = Path(__file__).resolve().parent.parent / "web" / "data" / "cctv.json"
# String dan komentar dikenali dulu supaya isinya tidak ikut diubah.
POTONGAN = re.compile(r'("(?:[^"\\]|\\.)*")|(/\*.*?\*/|//[^\n]*)|([A-Za-z_]\w*)(?=\s*:)|,(?=\s*[\]}])', re.S)


def baca(teks):
    def ubah(m):
        if m[1]:
            return m[1]
        if m[3]:
            return f'"{m[3]}"'
        return ""  # komentar dan koma penutup

    bersih = POTONGAN.sub(ubah, teks)
    mulai = bersih.index("window.STATIONS")
    return json.JSONDecoder().raw_decode(bersih, bersih.index("[", mulai))[0]


def main():
    if len(sys.argv) > 1:
        teks = Path(sys.argv[1]).read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(SUMBER, timeout=60) as r:
            teks = r.read().decode("utf-8")
    hasil = []
    for s in baca(teks):
        if not str(s.get("stream", "")).startswith("https://"):
            continue
        letak = s.get("coord")
        hasil.append({"id": s["id"], "nama": s["name"], "ruas": s["corridor"], "stream": s["stream"],
                      "halaman": s.get("sourceUrl", ""), "sumber": s.get("src", "Bina Marga"),
                      "akurasi": s.get("accuracy") if letak else None,
                      "ll": [letak[1], letak[0]] if letak else None})
    HASIL.parent.mkdir(parents=True, exist_ok=True)  # web/data tidak ikut di repo
    HASIL.write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(hasil)} kamera, {sum(1 for x in hasil if x['ll'])} berposisi, "
          f"{HASIL.stat().st_size / 1000:.0f} KB -> {HASIL}")


if __name__ == "__main__":
    main()
