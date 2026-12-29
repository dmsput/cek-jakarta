# Cek Jakarta (prototipe)

WebGIS informasi spasial Jakarta: setiap jawaban menampilkan peta atau angka beserta sumber dan cara analisisnya. Tema pertama: akses Transjakarta.

Pertanyaan yang dijawab: **siapa yang bisa berjalan kaki ke halte Transjakarta, dan siapa yang belum?**

## Apa yang bisa dilakukan

Cukup ketik pertanyaan di chat, cari nama tempat, atau klik peta. Jawabannya digambar di peta, dengan angka di kotak hasil, keterangan warna, dan bagian "Sumber dan cara analisis".

### Bertanya rute dan transportasi

![Rute Transjakarta dari Monas ke Ragunan digambar di peta, langkahnya di kotak hasil, chat di kanan bawah](docs/tampilan.png)

| Yang ingin diketahui | Contoh pertanyaan |
|---|---|
| Naik apa dari satu tempat ke tempat lain | "Dari Monas ke Ragunan naik apa?" |
| Halte, rute, jam operasi, tarif | "Halte sekitar Cipinang apa saja?", "Halte Harmoni dilewati bus apa?", "Tarif Transjakarta berapa?" |
| Halte paling sering dilewati bus | "Halte mana yang busnya paling sering?" |
| Stasiun MRT, LRT, KRL | "Stasiun MRT terdekat dari Blok M?" |
| Berapa warga yang terjangkau jalan kaki | "Kecamatan mana yang jangkauan BRT-nya paling rendah?" |

### Mengecek satu lokasi

![Kartu cek lokasi: halte, stasiun, rumah sakit, sekolah, pasar terdekat, catatan genangan, dan area 10 menit jalan kaki](docs/cek-lokasi.png)

Klik peta lalu **Cek lokasi ini**, ketik nama tempat di kotak cari, tekan **◎ Lokasi saya**, atau tulis "cek lokasi Stasiun Jatinegara". Yang tampil: kelurahan, penduduk, halte, stasiun, rumah sakit, puskesmas, sekolah, pasar, taman, cuaca, catatan genangan dalam 200 m, dan area 10 menit jalan kaki.

### Memantau kondisi kota

![Kualitas udara dari stasiun pantau di seluruh Jakarta, diwarnai menurut indeks ISPU](docs/kualitas-udara.png)

| Yang ingin diketahui | Contoh pertanyaan |
|---|---|
| Kualitas udara | "Kualitas udara di Kelapa Gading?" |
| Curah hujan hari ini | "Sedang hujan di mana?" |
| Pintu air | "Tinggi muka air sekarang?" |
| Cuaca, peringatan dini, gempa | "Nanti sore hujan tidak?", "Ada gempa terbaru?" |
| Riwayat genangan | "Daerah mana yang rawan banjir?" |

Bagian ini perlu internet, kecuali riwayat genangan.

### Mencari fasilitas dan informasi

- **Fasilitas:** "Ada berapa puskesmas di Cilincing?", "rumah sakit dekat Blok M".
- **Ruang dan wisata:** "jalur sepeda di Jakarta Selatan", "cagar budaya di Tambora", "wisata kuliner dekat Blok M", "kecamatan mana yang paling sedikit ruang hijaunya?"
- **Layanan warga:** "nomor darurat", "KTP hilang", "perpanjang SIM", "cara lapor jalan rusak".
- **Seputar Jakarta:** "kapan ulang tahun Jakarta?", dijawab dari kutipan Wikipedia.

### Di peta

- **▤ Lapisan:** halte, stasiun, ruang hijau, pintu air, riwayat genangan, jalur sepeda, cagar budaya, destinasi wisata, pos curah hujan, dan stasiun kualitas udara.
- **📹 CCTV:** ikon kamera muncul di peta; klik untuk siaran langsung.
- Tampilan menyesuaikan layar HP.

### Batasnya

Kemacetan belum ada, dan posisi bus belum ada di repo ini (lihat [uji terbaru](#uji-terbaru-koridor-dan-posisi-bus)). Rute dihitung dari jadwal (waktu di busnya dikoreksi), bukan keadaan jalan saat itu. Model bahasanya berjalan di PC sendiri tanpa GPU, jadi sebagian jawaban perlu puluhan detik, dan bisa keliru: angka di kotak hasil yang jadi pegangan.

*Peta dasar © OpenMapTiles, data © OpenStreetMap, disajikan OpenFreeMap. Sumber data lainnya ada di [Sumber data](#sumber-data).*

Mau ikut mengembangkan? Baca [CONTRIBUTING.md](CONTRIBUTING.md).

## Uji terbaru: koridor dan posisi bus

Diuji 29 Desember 2026 di PC pengembang. **Bagian ini belum ada di repo:** posisi busnya berasal dari sumber yang tidak resmi, jadi kode dan sumbernya tidak diterbitkan, dan menjalankan repo ini tidak menampilkan bus.

### Pilih koridor

![Garis semua koridor BRT menempel di jalan pada peta Jakarta, dengan nomor koridor di tiap garis](docs/uji-koridor.png)

Tombol bus memberi pilihan **BRT** atau **Bus lainnya**. Garis koridornya muncul; bus baru dimuat sesudah satu garis diklik.

### Bus di satu koridor

![Koridor 1 dengan 33 bus di sepanjang jalurnya, dan daftar halte berikut perkiraan menit untuk satu bus](docs/uji-bus.png)

Klik satu bus untuk melihat halte yang akan dilewatinya beserta perkiraan menit. Bus di luar jalur, atau yang diam lebih dari 5 menit, digambar abu-abu dan tidak ikut dihitung.

### Bertanya lewat chat

![Jawaban chat untuk "kapan bus 1 sampai di halte Tosari": jumlah bus per arah dan perkiraan menit tiba](docs/uji-chat.png)

Contoh: "kapan bus 1 sampai di halte Tosari?", "tampilkan bus 6A", "masih lama bus JAK.17?"

### Hasil uji

| Yang diuji | Hasil |
|---|---|
| Garis rute ditempelkan ke jalan OpenStreetMap | 691 trayek, 99,8% panjangnya menempel |
| Bus yang ikut tertangkap saat satu koridor dibuka, dibanding satu potret seluruh wilayah | BRT 368 dari 373 (99%); lainnya 2.649 dari 2.682 (99%) |
| Rute yang sedang ada busnya pada potret itu | BRT 30 dari 31; lainnya 176 dari 210 |
| Pemisahan bus parkir, koridor 9 sesudah dipantau 6 menit | 25 di jalur, 4 di luar jalur atau parkir |
| Lama jawaban chat tentang bus | sekitar 10 sampai 32 detik |

Belum diperiksa: menit tiba pada tampilan ini belum dicocokkan di lapangan, jam sibuk belum diuji, dan tampilan HP baru lewat simulasi. Bus yang tidak mengirim posisi tidak terlihat.

### Di layar HP Android

![Empat layar ukuran HP: peta dengan chat, bus di Koridor 1, daftar halte dengan perkiraan menit, dan jawaban chat](docs/uji-hp.png)

Gambar ini dari **simulasi layar HP** (393×852, layar sentuh) di browser, belum dari HP asli. Aplikasi Android-nya hanya membungkus halaman web ini; kodenya dan cara membuat APK ada di [android/](android/README.md).

Yang lolos di simulasi: peta terbuka, menyentuh garis koridor, menyentuh satu bus, bertanya lewat chat, tombol lokasi saya, dan memutar video CCTV. Satu masalah ditemukan dan sudah diperbaiki: saat panel CCTV dibuka, kotak cuaca terdorong keluar layar dan kotak pencarian menutupi pilihan ruas.

## Tahapan

| Tahap | Isi | Status |
|---|---|---|
| 1 | Data halte dari GTFS | jalan dengan data asli (CC BY 4.0) |
| 2 | Jangkauan jalan kaki 5, 10, 15 menit dari titik BRT (Valhalla) | jalan, belum divalidasi di lapangan |
| 3 | Persentase penduduk terlayani (WorldPop) | jalan, angka model |
| 4 | Chat dengan LLM lokal (llama.cpp): angka wilayah, halte terdekat, rute antar tempat, isi rute, rute di satu halte, dan tarif; peta dan kotak hasil muncul sesuai pertanyaan | jalan, lihat hasil uji |
| 5 | Pindah ke server yang online | belum |

Pemasangan WSL dan Docker: lihat [PASANG.md](PASANG.md).

## Versi publik (dipakai orang lain)

Isi `.env` dengan `UMUM=1` dan `HOST_TAMBAHAN=<nama host publik>`, buat lapisan penggantinya, lalu nyalakan. Server harus ada di belakang reverse proxy atau tunnel; lihat [KEAMANAN.md](KEAMANAN.md).

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\publik.py
```

| Bagian | Versi pribadi | Versi publik |
|---|---|---|
| Riwayat genangan, jalur sepeda | Jakarta Satu | dimatikan |
| Cagar budaya | Jakarta Satu | bangunan dan tugu bersejarah dari OpenStreetMap, penjelasan dari Wikipedia atau Wikidata |
| Destinasi wisata | Jakarta Satu | OpenStreetMap, penjelasan dari Wikipedia atau Wikidata |
| Kualitas udara | stasiun DLH | model [Open-Meteo](https://open-meteo.com/en/docs/air-quality-api) (CC BY 4.0, nonkomersial) dan sensor komunitas [AirGradient](https://www.airgradient.com) ([CC BY-SA 4.0](https://www.airgradient.com/documentation/kb/kb-diy-data-ownership-and-sharing/)), belum dikalibrasi |
| Pertanyaan | batas untuk seluruh aplikasi | ditambah batas per pengunjung; pilihan nama tidak disimpan; catatan gagal dihapus setelah 30 hari |

Lapisan pengganti lebih sedikit isinya (28 Desember 2026: 73 tempat bersejarah dan 203 destinasi) dan bukan daftar resmi.

Langkah memasang di server ada di [SERVER.md](SERVER.md).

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

Pencari rute (`app/rute.py`) memakai waktu di bus dari GTFS yang dikoreksi (di bawah), mengira waktu tunggu dari jarak antarbus (di bawah), dan paling banyak tiga kali naik. Kemacetan tidak dihitung dalam pencarian rute. `app/info.py` menjawab isi rute (halte dan jam operasi), rute di satu halte, dan tarif dari GTFS yang sama.

**Waktu tunggu.** Dikira setengah jarak antarbus menurut jadwal pada jam saat itu, dihitung dari semua rute sejenis yang sama-sama sampai ke halte tujuan, paling lama 20 menit. Di BRT boleh turun sampai 3 menit; di luar BRT tidak pernah di bawah 8 menit, karena rekaman posisi bus pada 28 Desember 2026 malam menunjukkan busnya jauh lebih jarang daripada jadwal. Variasi satu rute (misalnya yang berhenti di tengah jalan) tidak dijumlahkan, cukup yang tersering.

**Koreksi waktu di bus.** Jadwal GTFS menganggap bus melaju sekitar 12 km/jam, sehingga perkiraannya terlalu lama. Untuk tiap ruas antar halte, 6 menit pertama waktu jadwal dikali 0,68 dan sisanya dikali 0,33. Angkanya dari [Jakarta-Public-Transport](https://github.com/darren7753/Jakarta-Public-Transport) karya Mathew Darren Kusuma (lisensi MIT).

Diperiksa dengan posisi bus sungguhan selama 20 menit pada 28 Desember 2026 malam di sekitar Sudirman–Thamrin: perkiraan jam tiba rata-rata meleset 1,5 menit, dibanding sekitar 2,9 menit kalau jadwal dipakai apa adanya. Jam sibuk pagi belum diperiksa. Untuk menguji dengan rekaman GPS perjalanan sendiri:

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\uji_eta.py data\rekaman\perjalanan.gpx --rute 1
```

Untuk "halte sekitar Cipinang apa saja", buat daftar halte per kelurahan dan kecamatan (butuh geopandas dan pyogrio):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\wilayah.py
```

Untuk stasiun MRT/LRT/KRL, ruang hijau, dan lampu lalu lintas (dari OpenStreetMap, tanpa unduhan tambahan):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\rel.py
```

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\hijau.py
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\lampu.py
```

Daftar CCTV dibuat sekali dari repo jakarta-traffic-webgis dengan `python scripts\cctv.py`; `python scripts\cek_cctv.py` mengecek kamera yang siarannya masih menjawab. Jawaban layanan warga diambil persis dari berkas di `catatan/`.

Untuk riwayat genangan, jalur sepeda, cagar budaya, dan destinasi wisata (dari server peta Jakarta Satu, sekitar 4 MB):

```powershell
& "$env:LOCALAPPDATA\Python\bin\python3.exe" scripts\jakartasatu.py
```

[Syarat ketentuan Jakarta Satu](https://jakartasatu.jakarta.go.id/geoportal/syarat-ketentuan) (dibaca 28 Desember 2026) melarang memperbanyak, menyalin, menjual, atau mengeksploitasi bagian layanannya tanpa izin tertulis. Minta izin ke jakartasatu@jakarta.go.id sebelum memakainya; hasil unduhan tidak ikut di repo dan jangan disebarkan. Riwayat genangan adalah catatan kejadian, bukan peta risiko banjir. Curah hujan (Posko Banjir DSDA) dan kualitas udara (stasiun DLH lewat Jakarta Satu) diambil langsung saat diminta, tanpa unduhan; alamat curah hujan adalah berkas yang dipakai situs Posko Banjir, bukan API berdokumen. Kalau data stasiun udara tidak bisa diambil, dipakai perkiraan model ([Open-Meteo](https://open-meteo.com/en/docs/air-quality-api), CC BY 4.0, gratis untuk pemakaian nonkomersial).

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
| Halte dan rute | https://gtfs.transjakarta.co.id/files/file_gtfs.zip | sekitar 2,5 MB | CC BY 4.0, © PT Transportasi Jakarta ([pernyataan PPID](https://ppid.transjakarta.co.id/informasi/berkala)) |
| Jaringan jalan | https://download.geofabrik.de/asia/indonesia/java-latest.osm.pbf | sekitar 859 MB | ODbL (OpenStreetMap) |
| Penduduk 2026, 100 m | WorldPop R2025A, `idn_pop_2026_CN_100m_R2025A_v1.tif` | sekitar 170 MB | CC BY 4.0 (cek sebelum publikasi) |
| Genangan, jalur sepeda, cagar budaya, wisata | https://jakartasatu.jakarta.go.id/server/rest/services | sekitar 4 MB | **perlu izin tertulis** ([syarat](https://jakartasatu.jakarta.go.id/geoportal/syarat-ketentuan)) |
| Curah hujan (saat diminta) | https://poskobanjir.dsdadki.web.id/datacurahhujan.json | tidak disimpan | **tidak ada ketentuan**, hanya tanda hak cipta |
| Kualitas udara stasiun DLH (saat diminta) | https://jakartasatu.jakarta.go.id/server/rest/services | tidak disimpan | **perlu izin tertulis** (syarat Jakarta Satu) |
| Kualitas udara model, cadangan | https://air-quality-api.open-meteo.com | tidak disimpan | CC BY 4.0, gratis nonkomersial |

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
