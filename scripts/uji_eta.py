"""Uji perkiraan jam tiba dengan rekaman GPS perjalanan naik Transjakarta.

Pakai:  python scripts/uji_eta.py data/rekaman/perjalanan.gpx --rute 1
        (arah dan variasi rutenya dipilih otomatis)

Cara kerjanya:
1. tiap titik rekaman ditempelkan ke garis rute, sehingga diketahui sudah sejauh apa;
2. perkiraan tiba = waktu tempuh ruas yang tersisa sampai halte tujuan;
3. waktu tiba sebenarnya = saat rekaman melewati halte itu.

Dua perkiraan dibandingkan: "jadwal" (GTFS apa adanya) dan "koreksi".
Angka koreksi berasal dari github.com/darren7753/Jakarta-Public-Transport
(lisensi MIT, (c) Mathew Darren Kusuma), diukur dari satu rekaman pada 21
Desember 2026. Alat ini untuk memeriksanya dengan rekaman sendiri.

Rekaman memuat jejak lokasi pribadi: simpan di data/rekaman/ (tidak ikut git).
"""

import argparse
import json
import math
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

POLA = Path(__file__).resolve().parent.parent / "data" / "hasil" / "pola.json"

JAUH = 60          # meter; titik yang lebih jauh dari garis rute diabaikan
SAMPAI = 30        # meter sebelum halte sudah dianggap tiba
SELANG = 30        # detik antar titik yang dinilai
LOMPAT = 400       # meter; kalau jejaknya melompat lebih jauh, waktu tibanya tidak diketahui
PANJANG, DALAM_KOTA, LANCAR = 360, 0.68, 0.33   # koreksi waktu antar dua halte


def xy(lat, lon):
    """Meter di sekitar Jakarta; cukup teliti untuk jarak sependek ini."""
    return ((lon - 106.8) * 110600, (lat + 6.2) * 110900)


def baca_gpx(berkas):
    titik = []
    for el in ET.parse(berkas).iter():
        if el.tag.split("}")[-1] != "trkpt":
            continue
        waktu = next((a.text for a in el if a.tag.split("}")[-1] == "time"), None)
        if waktu:
            t = datetime.fromisoformat(waktu.strip().replace("Z", "+00:00")).timestamp()
            titik.append((t, float(el.get("lat")), float(el.get("lon"))))
    return sorted(titik)


class Garis:
    def __init__(self, koordinat):                      # [[lon, lat], ...]
        self.p = [xy(lat, lon) for lon, lat in koordinat]
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + math.dist(a, b))

    def dekat(self, q, dari, sampai):
        """(jarak ke garis, meter dari awal) untuk titik terdekat di antara dua posisi."""
        hasil = (math.inf, dari)
        for i in range(1, len(self.p)):
            a, b = self.s[i - 1], self.s[i]
            if b < dari or a > sampai or b == a:
                continue
            (ax, ay), (bx, by) = self.p[i - 1], self.p[i]
            dx, dy, pj = bx - ax, by - ay, b - a
            u = ((q[0] - ax) * dx + (q[1] - ay) * dy) / (pj * pj)
            u = min(1.0, (sampai - a) / pj, max(0.0, (dari - a) / pj, u))
            d = math.hypot(ax + u * dx - q[0], ay + u * dy - q[1])
            if d < hasil[0]:
                hasil = (d, a + u * pj)
        return hasil

    def pertama(self, q):
        """Cocokan paling awal; rute melingkar melewati tempat yang sama dua kali."""
        dari = 0.0
        while dari <= self.s[-1]:
            d, s = self.dekat(q, dari, dari + 250)
            if d <= JAUH:
                # titik terdekat bisa sedikit lewat batas potongan 250 m
                return self.dekat(q, max(0.0, s - 100), s + 100)
            dari += 250
        return (math.inf, 0.0)


def jarak_halte(pola, halte, garis):
    hasil = []
    for i, h in enumerate(pola["halte"]):
        lat, lon = halte[h][:2]
        n = pola["indeks"][i]
        dari, sampai = garis.s[max(0, n - 1)], garis.s[min(len(garis.s) - 1, n + 1)]
        hasil.append(max(garis.dekat(xy(lat, lon), dari, sampai)[1], hasil[-1] if hasil else 0))
    return hasil


def lacak(titik, garis):
    """[(waktu, meter dari awal rute)]; posisinya tidak pernah mundur."""
    jejak = []
    for t, lat, lon in titik:
        q = xy(lat, lon)
        if not jejak:
            d, s = garis.pertama(q)
        else:
            t0, s0 = jejak[-1]
            d, s = garis.dekat(q, max(0.0, s0 - 80), s0 + max(300, 25 * (t - t0) + 150))
            s = max(s, s0)
        if d <= JAUH:
            jejak.append((t, s))
    return jejak


def waktu_tiba(jejak, s_halte):
    """{nomor halte: waktu rekaman melewatinya}; hanya halte di depan titik pertama."""
    hasil, i = {}, 1
    for k, sh in enumerate(s_halte):
        target = sh - SAMPAI
        if not jejak or target <= jejak[0][1]:
            continue
        if k and sh - s_halte[k - 1] < SAMPAI:
            continue                                    # halte ganda di titik yang sama
        while i < len(jejak) and jejak[i][1] < target:
            i += 1
        if i == len(jejak):
            break
        (t0, s0), (t1, s1) = jejak[i - 1], jejak[i]
        if s1 - s0 > LOMPAT:
            continue                                    # sinyal hilang atau rute yang salah
        hasil[k] = t0 + (t1 - t0) * ((target - s0) / (s1 - s0) if s1 > s0 else 1)
    return hasil


def koreksi(detik):
    return min(detik, PANJANG) * DALAM_KOTA + max(detik - PANJANG, 0) * LANCAR


def ruas(pola):
    """Detik menurut jadwal antar halte berurutan, apa adanya dan setelah dikoreksi."""
    jadwal = [(b - a) * 60 for a, b in zip(pola["menit"], pola["menit"][1:])]
    return {"jadwal": jadwal, "koreksi": [koreksi(x) for x in jadwal]}


def sisa_detik(lama, s_halte, s, k):
    """Perkiraan detik dari posisi s sampai halte ke-k: sisa ruas sekarang + ruas berikutnya."""
    j = 0
    while j + 1 < k and s_halte[j + 1] <= s:
        j += 1
    pj = s_halte[j + 1] - s_halte[j]
    bagian = min(1.0, max(0.0, (s_halte[j + 1] - s) / pj)) if pj > 0 else 0.0
    return lama[j] * bagian + sum(lama[j + 1:k])


def pilih_pola(data, rute, titik):
    calon = [p for p in data["pola"] if p["rute"].upper() == rute.upper()]
    if not calon:
        sys.exit(f"Rute {rute} tidak ada di data.")
    hasil = []
    for p in calon:
        garis = Garis(p["garis"])
        s_halte = jarak_halte(p, data["halte"], garis)
        jejak = lacak(titik, garis)
        tiba = waktu_tiba(jejak, s_halte)
        hasil.append((len(tiba), len(jejak), p, s_halte, jejak, tiba))
    # halte terbanyak; kalau seri, titik terbanyak lalu variasi rute yang terpendek
    terbaik = max(hasil, key=lambda x: (x[0], x[1], -len(x[3])))
    if terbaik[0] < 2:
        sys.exit("Rekaman tidak cocok dengan rute itu (kurang dari 2 halte terlewati).")
    return terbaik[2:]


def nilai(pola, s_halte, jejak, tiba):
    """Selisih perkiraan dan kenyataan (menit) per cara, dikelompokkan menurut jauhnya."""
    lama = ruas(pola)
    kelompok = ["di bawah 5 menit", "5 sampai 15 menit", "di atas 15 menit"]
    selisih = {c: {g: [] for g in kelompok} for c in lama}
    terakhir = -math.inf
    for t, s in jejak:
        if t - terakhir < SELANG:
            continue
        terakhir = t
        for k, t_tiba in tiba.items():
            if t_tiba <= t or s_halte[k] - SAMPAI <= s or k == 0:
                continue
            nyata = (t_tiba - t) / 60
            g = kelompok[0 if nyata < 5 else 1 if nyata <= 15 else 2]
            for c in lama:
                selisih[c][g].append(sisa_detik(lama[c], s_halte, s, k) / 60 - nyata)
    return selisih


def main():
    a = argparse.ArgumentParser(description="Uji perkiraan jam tiba dari rekaman GPS.")
    a.add_argument("rekaman", help="berkas .gpx dari aplikasi perekam GPS")
    a.add_argument("--rute", required=True, help="nomor rute, misalnya 1 atau 6H")
    a.add_argument("--pola", default=str(POLA), help="pola.json (bawaan: data/hasil)")
    o = a.parse_args()

    with open(o.pola, encoding="utf-8") as f:
        data = json.load(f)
    titik = baca_gpx(o.rekaman)
    if len(titik) < 10:
        sys.exit("Rekaman terlalu pendek atau tidak memuat waktu.")
    pola, s_halte, jejak, tiba = pilih_pola(data, o.rute, titik)
    nama = lambda k: data["halte"][pola["halte"][k]][2]
    lama = ruas(pola)

    print(f"Rute {pola['rute']} arah {nama(len(pola['halte']) - 1)}")
    print(f"Titik rekaman: {len(titik)}, menempel di rute: {len(jejak)}\n")

    print("Waktu antar halte (menit)")
    print(f"{'dari -> ke':44s}{'nyata':>7s}{'jadwal':>8s}{'koreksi':>9s}")
    jumlah = [0.0, 0.0, 0.0]
    urut = sorted(tiba)
    for i, k in zip(urut, urut[1:]):
        x = [(tiba[k] - tiba[i]) / 60, sum(lama["jadwal"][i:k]) / 60, sum(lama["koreksi"][i:k]) / 60]
        jumlah = [p + q for p, q in zip(jumlah, x)]
        print(f"{(nama(i) + ' -> ' + nama(k))[:43]:44s}{x[0]:7.1f}{x[1]:8.1f}{x[2]:9.1f}")
    print(f"{'JUMLAH':44s}{jumlah[0]:7.1f}{jumlah[1]:8.1f}{jumlah[2]:9.1f}")
    if jumlah[1]:
        print(f"Waktu nyata = {jumlah[0] / jumlah[1]:.2f} x jadwal\n")

    print("Ketepatan perkiraan tiba (menit). Condong + berarti perkiraan terlalu lama.")
    print(f"{'jarak ke halte':20s}{'cara':10s}{'contoh':>7s}{'meleset':>9s}{'condong':>9s}")
    selisih = nilai(pola, s_halte, jejak, tiba)
    for g in selisih["jadwal"]:
        for c in selisih:
            x = selisih[c][g]
            if x:
                print(f"{g:20s}{c:10s}{len(x):7d}{sum(map(abs, x)) / len(x):9.1f}{sum(x) / len(x):+9.1f}")


if __name__ == "__main__":
    main()
