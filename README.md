# Cek Jakarta (prototipe)

WebGIS informasi spasial Jakarta: setiap jawaban menampilkan peta atau angka beserta sumber dan cara analisisnya. Tema pertama: akses Transjakarta.

Pertanyaan yang dijawab: **siapa yang bisa berjalan kaki ke halte Transjakarta, dan siapa yang belum?**

![Tampilan dashboard Cek Jakarta: peta dengan rute Transjakarta dari Monas ke Ragunan, kotak hasil di kiri, chat di kanan bawah](docs/tampilan.png)

*Contoh: bertanya "dari Monas ke Ragunan naik apa?" di chat. Rute digambar di peta, langkahnya tampil di kotak hasil. Peta dasar © OpenMapTiles, data © OpenStreetMap, disajikan OpenFreeMap.*

Mau ikut mengembangkan? Baca [CONTRIBUTING.md](CONTRIBUTING.md).

## Tahapan

| Tahap | Isi | Status |
|---|---|---|
| 1 | Data halte dari GTFS | jalan dengan data asli (lisensi belum dicek) |
| 2 | Jangkauan jalan kaki 5, 10, 15 menit dari titik BRT (Valhalla) | jalan, belum divalidasi di lapangan |
| 3 | Persentase penduduk terlayani (WorldPop) | jalan, angka model |
| 4 | Chat dengan LLM lokal (llama.cpp): angka wilayah, halte terdekat, rute antar tempat, isi rute, rute di satu halte, dan tarif; peta dan kotak hasil muncul sesuai pertanyaan | jalan, lihat hasil uji |
| 5 | Pindah ke server yang online | belum |

Pemasangan WSL dan Docker: lihat [PASANG.md](PASANG.md).

## Menyalakan dan mematikan

Klik dua kali **`Nyalakan Cek Jakarta.bat`**. Jendelanya dibiarkan terbuka (boleh dikecilkan); peta terbuka sendiri, dan chat siap setelah muncul "model siap" (3–4 menit). Untuk berhenti, klik dua kali **`Matikan Cek Jakarta.bat`**: kontainer dihentikan dan Ubuntu ditutup, termasuk program lain yang sedang jalan di Ubuntu itu.

Bagian di bawah ini hanya untuk membangun ulang datanya.

## Membuka dari luar (hanya perangkat sendiri)

Lewat Tailscale: `tailscale serve --bg 8000` di PC ini, lalu buka `https://<nama-pc>.<jaringan>.ts.net` dari perangkat yang masuk ke akun yang sama. Nama itu harus ada di berkas `.env` (`HOST_TAMBAHAN=...`). Mematikan akses luar: `tailscale serve --https=443 off`. PC harus menyala, tidak tidur, dan Cek Jakarta berjalan.

## Menjalankan tahap 1

Dari folder `E:\webgis-indonesia`. Simpan GTFS Transjakarta sebagai `data/gtfs/transjakarta_gtfs.zip`, lalu:

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\halte.py data\gtfs\transjakarta_gtfs.zip web\data\halte.geojson
```

Halaman petanya mulai kosong dan diisi lewat chat, jadi untuk melihat hasilnya pakai `docker compose up` (tahap 4).

## Menjalankan tahap 2

Simpan peta Jawa sebagai `data/osm/java-latest.osm.pbf`. Di dalam Ubuntu:

```text
bash /mnt/e/webgis-indonesia/scripts/bangun_graf.sh
bash /mnt/e/webgis-indonesia/scripts/hitung_jangkauan.sh
bash /mnt/e/webgis-indonesia/scripts/hitung_jangkauan.sh semua
```

Lalu di PowerShell (butuh geopandas):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\gabung.py data\hasil\isochrone_brt.geojson web\data\jangkauan.geojson
```

### Hasil (24 Desember 2026)

| Waktu | Luas gabungan (kumulatif) |
|---|---|
| 5 menit | 65,6 km² |
| 10 menit | 165,6 km² |
| 15 menit | 254,0 km² |

- 536 titik BRT dihitung, tidak ada yang gagal, semuanya berjarak paling jauh 50 m dari jalan.
- Asumsi: kecepatan 5,1 km/jam, pengaturan pejalan kaki bawaan Valhalla, tanpa data ketinggian.
- Belum diperiksa: apakah akses ke halte (JPO, penyeberangan) tergambar benar di OpenStreetMap.
- Perlu dicek, karena area 5 menitnya kurang dari 10% lingkaran penuh: Galur, Jembatan Dua, Jakarta International Stadium, Simpang Cempaka.

## Menjalankan tahap 3

Simpan raster WorldPop di `data/penduduk/`, hitung isochrone BRT dan `semua` (tahap 2), lalu di PowerShell (butuh geopandas, pyogrio, rasterio):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\penduduk.py
```

### Hasil: penduduk Jakarta daratan yang terjangkau jalan kaki

| Waktu | Titik BRT | Semua layanan |
|---|---|---|
| 5 menit | 10,3% | 73,7% |
| 10 menit | 28,6% | 94,1% |
| 15 menit | 44,3% | 98,3% |

- Jakarta daratan = 5 kota administrasi (batas dari OpenStreetMap, 42 kecamatan), tanpa Kepulauan Seribu.
- Total penduduk WorldPop 2026: 11.162.509 jiwa, sekitar 4% di atas angka BPS SUPAS 2025 untuk seluruh provinsi (10,72 juta, [dikutip Republika](https://ekonomi.republika.co.id/berita/tem076370/jumlah-penduduk-jakarta-107-juta-didominasi-milenial-dan-gen-z); publikasi BPS aslinya belum dicek). Angka per kota belum dibandingkan.
- Sebaran penduduk di dalam kota adalah hasil model.
- Frekuensi dan jam operasi bus tidak diperhitungkan.

## Menjalankan chat (tahap 4)

Buat dulu daftar tempat untuk pencarian halte terdekat (PowerShell, butuh pyogrio dan shapely):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\tempat.py
```

Untuk pertanyaan rute ("dari A ke B naik apa"), buat juga pola rute dari GTFS:

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\pola.py
```

Pencari rute (`app/rute.py`) memakai waktu di bus dari GTFS, menganggap menunggu 8 menit tiap naik, dan paling banyak tiga kali naik. Kemacetan dan jam operasi tidak dihitung dalam pencarian rute. `app/info.py` menjawab isi rute (halte dan jam operasi), rute di satu halte, dan tarif dari GTFS yang sama.

Untuk "halte sekitar Cipinang apa saja", buat daftar halte per kelurahan dan kecamatan (butuh geopandas dan pyogrio):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\wilayah.py
```

Untuk stasiun MRT/LRT/KRL dan ruang hijau (dari OpenStreetMap, tanpa unduhan tambahan):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\rel.py
```

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\hijau.py
```

Yang bisa ditanyakan atau diklik:

- Ketik nama tempat di **kotak cari** (kiri atas), atau tekan **◎ Lokasi saya**: keduanya menampilkan kartu "Cek lokasi" tanpa menunggu model.
- Kotak **📹 CCTV** (kanan atas): dibuka, ikon kamera muncul di peta; klik ikon untuk siaran langsung. Daftar kameranya dibuat sekali dari repo jakarta-traffic-webgis: `python scripts\cctv.py`. Cek kamera mana yang siarannya masih menjawab: `python scripts\cek_cctv.py`.
- Tombol **▤ Lapisan**: halte, stasiun, ruang hijau, pintu air, riwayat genangan, genangan berulang, jalur sepeda, cagar budaya, dan destinasi wisata di peta.
- "Daerah mana yang rawan banjir?", "riwayat genangan di Kelapa Gading", "jalur sepeda di Jakarta Selatan", "cagar budaya di Tambora", "wisata kuliner dekat Blok M", "kualitas udara sekarang". "Cek lokasi" juga menyebut catatan genangan dalam 200 m.
- Klik peta lalu **Cek lokasi ini**, atau "cek lokasi Stasiun Jatinegara": kelurahan, penduduk, halte, stasiun, rumah sakit, puskesmas, sekolah, pasar, taman, cuaca, dan area 10 menit jalan kaki.
- "Ada berapa puskesmas di Cilincing?", "rumah sakit dekat Blok M".
- "Stasiun MRT terdekat dari Blok M?" (letak stasiun saja; jadwal dan tarif rel tidak ada).
- "Halte mana yang busnya paling sering?" (pukul 07.00–08.00 menurut jadwal).
- "Kecamatan mana yang paling sedikit ruang hijaunya?" (batas bawah: hanya yang terpetakan).
- "Ada gempa terbaru?", "ada peringatan cuaca ekstrem?", "tinggi muka air sekarang?" (perlu internet).

- Layanan warga: "nomor darurat", "KTP hilang", "bikin KTP baru", "perpanjang SIM", "cara lapor jalan rusak". Dijawab persis dari berkas di `catatan/`.

Untuk riwayat genangan, jalur sepeda, cagar budaya, dan destinasi wisata (dari server peta Jakarta Satu, sekitar 4 MB):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\jakartasatu.py
```

Ketentuan pakai layanan Jakarta Satu tidak tertulis, jadi hasil unduhannya untuk dipakai sendiri: tidak ikut di repo, dan jangan disebarkan sebelum izinnya jelas. Riwayat genangan adalah catatan kejadian, bukan peta risiko banjir. Kualitas udara di kotak cuaca adalah perkiraan model ([Open-Meteo](https://open-meteo.com/en/docs/air-quality-api), CC BY 4.0, gratis untuk pemakaian nonkomersial), bukan alat ukur.

Belum ada: posisi bus dan kemacetan.

Untuk pertanyaan umum tentang Jakarta, unduh artikel Wikipedia bahasa Indonesia (CC BY-SA 4.0) lalu buat indeksnya. Unduhan sengaja pelan sesuai batas Wikimedia dan bisa dilanjutkan kalau terputus:

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" -u scripts\artikel.py
```

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\indeks.py
```

Catatan sendiri bisa ditaruh sebagai berkas `.md` di `data/pengetahuan/` (baris pertama judul, boleh ada baris `Sumber: ...`), lalu jalankan `indeks.py` lagi.

Kotak cuaca di kanan atas mengambil prakiraan BMKG lewat layanan (perlu internet; tanpa internet kotaknya tidak tampil).

Lalu simpan `Qwen3.5-4B-Q4_K_M.gguf` (dari https://huggingface.co/unsloth/Qwen3.5-4B-GGUF) di `data/model/`. Di dalam Ubuntu, dari `/mnt/e/webgis-indonesia`:

```text
docker compose up
```

Buka http://localhost:8000 . Hentikan dengan Ctrl+C. Terminal Ubuntu harus tetap terbuka selama dipakai. Setelah dinyalakan, model perlu sekitar 3–4 menit sebelum siap menjawab (di log `app` muncul "model siap").

Uji 29 pertanyaan (PowerShell, selagi layanan jalan):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\uji_chat.py
```

Chat mengingat 3 giliran terakhir per tab (hanya di memori, hilang kalau layanan dimatikan). Model hanya memilih fungsi baca di `app/server.py`; angka aslinya tampil di kotak hasil di sebelah kiri.

Uji pertanyaan lanjutan dan pemisahan antar tab:

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\uji_percakapan.py
```

### Belajar dari pertanyaan yang gagal

Modelnya tidak dilatih ulang. Ada dua hal yang otomatis, keduanya di `data/belajar/`:

| Berkas | Isi |
|---|---|
| `gagal.jsonl` | pertanyaan yang tidak terjawab (waktu, teks, sebab). Dibaca berkala untuk memutuskan data atau fungsi apa yang perlu ditambah. Berhenti bertambah di sekitar 1 MB. |
| `sebutan.json` | nama yang tidak dikenali beserta tempat yang dipilih pengguna lewat tombol "maksud Anda …?" |

Kalau pilihannya keliru, tekan "Bukan itu, lupakan" di kotak hasil, atau hapus barisnya di `sebutan.json`. Calon hanya muncul kalau nama sama sekali tidak ditemukan; nama yang cocok ke tempat yang salah tidak terdeteksi.

Uji alurnya (selagi layanan jalan):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\uji_belajar.py
```

### Hasil uji (24 Desember 2026, i5-10400 tanpa GPU)

- 10 pertanyaan pertama: 9 benar. Yang gagal (angka satu kota) sudah diperbaiki dan diuji ulang satu kali.
- Lama jawaban 14 sampai 55 detik untuk pertanyaan data; sekitar 3 sampai 7 detik untuk penolakan.
- Pertanyaan lanjutan (4 percakapan, 7 pertanyaan): 7 lulus.
- Halte terdekat: pencocokan nama tempat sederhana, dan jarak diukur dari titik tengah lokasi.

## Sumber data

| Data | Sumber | Ukuran | Lisensi |
|---|---|---|---|
| Halte dan rute | https://gtfs.transjakarta.co.id/files/file_gtfs.zip | sekitar 2,5 MB | **belum dicek** |
| Jaringan jalan | https://download.geofabrik.de/asia/indonesia/java-latest.osm.pbf | sekitar 859 MB | ODbL (OpenStreetMap) |
| Penduduk 2026, 100 m | WorldPop R2025A, `idn_pop_2026_CN_100m_R2025A_v1.tif` | sekitar 170 MB | CC BY 4.0 (cek sebelum publikasi) |
| Genangan, jalur sepeda, cagar budaya, wisata | https://jakartasatu.jakarta.go.id/server/rest/services | sekitar 4 MB | **tidak tertulis** |
| Kualitas udara (model, saat diminta) | https://air-quality-api.open-meteo.com | tidak disimpan | CC BY 4.0, gratis nonkomersial |

Data penduduk WorldPop adalah hasil pemodelan, bukan sensus per rumah. Angkanya perlu dibandingkan dengan data BPS sebelum diklaim.

### Catatan isi GTFS (diunduh 24 Desember 2026, `Last-Modified` 20 November 2026)

- 241 rute, 7.875 titik naik. Satu halte bisa punya lebih dari satu titik (tiap arah atau peron).
- Layanan BRT: 536 titik, terdiri dari 248 stasiun induk ditambah 4 titik tanpa induk.
- Jenis layanan (BRT, Mikrotrans, dan lain-lain) dibaca dari `route_desc`.
- Kalender memuat rentang 2004 sampai 2027, jadi rentang itu tidak membuktikan jadwalnya mutakhir.

## Keamanan

Lihat [KEAMANAN.md](KEAMANAN.md). Server uji hanya mendengarkan di `127.0.0.1`.

## Lisensi

Kode: MIT, lihat [LICENSE](LICENSE). Data dan model mengikuti lisensi sumbernya masing-masing (lihat Sumber data dan CONTRIBUTING.md).
