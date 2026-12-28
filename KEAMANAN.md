# Checklist Keamanan Server WebGIS

Dicatat 24 Desember 2026. Status: **sebagian kecil diterapkan** (prototipe lokal, belum ada server publik).

## Akses dari internet
- [ ] Tunnel hanya diarahkan ke port aplikasi web (contoh: 8000)
- [x] Server model (llama.cpp, 8080) tidak bisa dijangkau dari luar; Valhalla dipakai di dalam container `app`, tanpa port sendiri
- [ ] Tidak ada port yang diteruskan di router
- [ ] Di server Oracle: hanya port yang dibutuhkan yang dibuka, login SSH memakai kunci

## Pemisahan dari file kerja
- [ ] Semua layanan berjalan di Docker
- [x] Server model hanya di jaringan internal Docker, tanpa `ports:` ke luar
- [x] Folder kerja tidak dihubungkan (mount) ke container
- [x] Container hanya boleh memakai `/mnt/e/webgis-indonesia`, bukan seluruh `/mnt/e`
- [ ] Ingat: WSL secara bawaan bisa membaca drive Windows, jadi WSL saja belum memisahkan
- [ ] Kalau PC milik kantor, sudah ada izin sebelum dibuka ke internet

## Aplikasi dan LLM
- [x] Hanya ada endpoint bertugas tertentu (`/chat`, `/jangkauan`), bukan proxy yang meneruskan apa saja
- [x] LLM hanya memanggil fungsi baca, tanpa SQL bebas
- [x] Panjang pertanyaan dan jumlah permintaan dibatasi (per pengunjung hanya di mode umum)
- [ ] Login dipasang kalau situs tidak untuk umum

## Data yang disimpan (fitur belajar)
- [x] Container `app` hanya boleh menulis ke satu folder: `data/belajar`
- [x] Yang dicatat hanya waktu, teks pertanyaan, dan sebab gagal; tanpa IP atau pengenal tab
- [x] Sebutan baru hanya bisa dipilih dari calon yang ditawarkan aplikasi, bukan diisi bebas
- [x] Mode umum: pengunjung tidak bisa mengubah `sebutan.json`; pilihannya diingat per tab di memori saja
- [x] Mode umum: halaman memberi tahu bahwa pertanyaan gagal dicatat; catatannya di `gagal_umum.jsonl` dan dihapus setelah 30 hari
- [ ] Sebelum dibuka ke internet: periksa isi `data/belajar/sebutan.json` (tetap dipakai, hanya dibaca)

## Rahasia dan perawatan
- [ ] API key dan password tidak ada di repo atau situs statis
- [ ] Kunci privat SSH disimpan aman, tidak dikirim lewat chat atau email
- [ ] Log tidak mencetak password atau key
- [ ] Sistem, Docker image, dan model bahasa diperbarui berkala
- [ ] Konfigurasi dan data dicadangkan di luar server

Diperiksa 24 Desember 2026 pada prototipe lokal: hanya `app` yang punya port, terikat ke 127.0.0.1; host asing, jalur di luar `web/`, dan isi bukan JSON ditolak; container LLM tidak punya akses internet.

## Mode umum (dipakai orang lain)

Dinyalakan dengan `UMUM=1` di berkas `.env`; tanpa itu perilakunya sama seperti sebelumnya. Diuji 28 Desember 2026 di PC ini.

- [x] Batas per pengunjung per menit: 4 pertanyaan, 90 pencarian, 10 cek lokasi, 20 CCTV, 30 data kondisi kota; satu pengunjung hanya satu pertanyaan sekaligus. Batas seluruh aplikasi tetap ada.
- [ ] Wajib di belakang reverse proxy atau tunnel yang menambahkan `X-Forwarded-For`. Tanpa itu alamat pengunjung bisa dipalsukan dan hanya batas seluruh aplikasi yang berlaku.
- [x] Data Jakarta Satu tidak disajikan: genangan dan jalur sepeda dimatikan; cagar budaya dan wisata diganti OpenStreetMap + Wikipedia (`scripts/publik.py`); stasiun udara diganti model Open-Meteo dan sensor komunitas AirGradient.
- [x] Hanya berkas yang terdaftar di `BERKAS_UMUM` (`app/server.py`) yang disajikan.
- [ ] Di server publik, jangan jalankan `scripts/jakartasatu.py`.
- [ ] Model menjawab satu pertanyaan sekaligus (CPU), jadi hanya cukup untuk sedikit pengunjung.

## Uji sebelum dipublikasikan
- [ ] Dari jaringan lain (misalnya data seluler), alamat publik hanya menampilkan aplikasi
- [ ] Alamat milik server model seperti `/v1/models` tidak membalas daftar model

Checklist ini mengurangi risiko, bukan menghilangkannya. Pilihan paling aman tetap mesin terpisah yang tidak menyimpan file kerja.

## Permintaan ke internet

- [x] Layanan hanya menghubungi alamat tetap ini, tanpa isi pertanyaan atau data pengguna: prakiraan cuaca BMKG (`www.bmkg.go.id/publik/cuaca/`, lima kode wilayah, disimpan 30 menit), gempa (`data.bmkg.go.id`), peringatan dini (`www.bmkg.go.id/alerts/nowcast/id`), dan tinggi muka air (`poskobanjir.dsdadki.web.id/datatma.json`), tiga yang terakhir disimpan 10 menit.
- [x] `/api/lokasi` hanya menerima dua angka koordinat di sekitar Jakarta dan judul pendek (30 permintaan per menit). Titik yang diklik atau posisi dari "Lokasi saya" tidak disimpan.
- [x] CCTV: layanan tidak meneruskan atau merekam video. Browser pengguna terhubung langsung ke server operator hanya saat sebuah kamera diklik (operator melihat alamat IP pengguna). Pemutar hls.js dari jsDelivr diikat dengan hash integritas.
- [x] Saat kamera Jasa Marga diklik, layanan membaca halaman ruasnya di `binamarga.pu.go.id` untuk alamat siaran terbaru (disimpan 10 menit). Yang diterima hanya pengenal kamera dari daftar; alamat halamannya tetap.
- [x] `scripts/cek_cctv.py` (dijalankan manual) hanya meminta daftar putar tiap kamera ke server operatornya, tanpa mengunduh video.
- [x] Akses dari luar hanya lewat `tailscale serve` (perangkat di akun Tailscale sendiri, HTTPS). `funnel` (publik) tidak dipakai; port aplikasi tetap di 127.0.0.1. Nama PC tercatat di log sertifikat publik.
- [ ] Sebelum dibuka ke jaringan kantor atau umum: minta izin IT; aplikasi belum punya login.
- [ ] Sebelum dibuka ke umum: cek syarat penggunaan siaran CCTV tiap operator. Hanya jenis kendaraan dan kepadatan; tidak ada pembacaan pelat atau penyimpanan gambar. Dicek 28 Desember 2026: binamarga.pu.go.id tidak mencantumkan ketentuan siaran; jakcctv.jakarta.go.id meminta login, jadi pemakaian siarannya perlu ditanyakan; situs operator tol lain belum dicek.
- [x] `/api/kutipan` hanya membaca indeks artikel lokal (120 per menit, panjang pertanyaan dibatasi).
- [x] `/api/cari` mencari di data lokal saja (120 per menit); ketikan dikirim di badan permintaan, jadi tidak ikut tercatat di log.
- [ ] Alamat tinggi muka air dan curah hujan adalah berkas data yang dipakai situs Posko Banjir, bukan API resmi berdokumen. Sebelum dibuka ke umum: tanyakan izinnya ke Dinas SDA, dan minta izin tertulis Jakarta Satu (syaratnya melarang penyalinan tanpa izin).
- [x] Teks artikel dan balasan BMKG diperlakukan sebagai data: model hanya punya fungsi baca, dan halaman menampilkannya lewat `textContent`.
- [ ] Container `app` masih bisa mengakses internet (jaringan `luar`). Sebelum dibuka ke umum, batasi keluarannya.
