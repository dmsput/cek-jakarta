"""Cek siaran tiap kamera CCTV: apakah daftar putarnya (.m3u8) masih menjawab. Video tidak diunduh.

    python scripts/cek_cctv.py
Hasil: data/hasil/cek_cctv.json
"""

import json
import os
import sys
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

AKAR = Path(__file__).resolve().parent.parent
os.environ.setdefault("CCTV_JSON", str(AKAR / "web/data/cctv.json"))
sys.path.insert(0, str(AKAR / "app"))
import cctv  # noqa: E402  (alamat Jasa Marga diambil yang terbaru)

sys.stdout.reconfigure(encoding="utf-8")


def cek(k):
    try:
        minta = urllib.request.Request(cctv.siaran(k["id"]), headers={"User-Agent": "cek-jakarta-prototipe/0.1"})
        with urllib.request.urlopen(minta, timeout=12) as r:
            hidup = r.read(2000).lstrip().startswith(b"#EXTM3U")
        sebab = "" if hidup else "bukan daftar putar"
    except Exception as e:  # server pihak lain bisa gagal dengan banyak cara
        sebab = f"{type(e).__name__}: {e}"[:80]
    return {"id": k["id"], "nama": k["nama"], "ruas": k["ruas"], "server": urlsplit(k["stream"]).hostname, "sebab": sebab}


kamera = json.loads((AKAR / "web/data/cctv.json").read_text(encoding="utf-8"))
with ThreadPoolExecutor(6) as antre:
    hasil = list(antre.map(cek, kamera))
(AKAR / "data/hasil/cek_cctv.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=1), encoding="utf-8")
semua, mati = Counter(h["server"] for h in hasil), Counter(h["server"] for h in hasil if h["sebab"])
for server, n in semua.most_common():
    print(f"{server}: {n - mati[server]}/{n} menjawab")
for sebab, n in Counter(h["sebab"] for h in hasil if h["sebab"]).most_common(6):
    print(f"  gagal {n}x: {sebab}")
print(f"total {len(hasil) - sum(mati.values())} dari {len(hasil)} menjawab")
