# Ikut mengembangkan Cek Jakarta

Terima kasih sudah mau membantu. Ini masih prototipe.

## Menyiapkan

1. Pasang WSL dan Docker: [PASANG.md](PASANG.md).
2. Data dan model **tidak ada di repo** (ukurannya besar dan lisensinya berbeda-beda). Unduh dan bangun sendiri mengikuti urutan di [README.md](README.md): GTFS, peta OpenStreetMap, graf jalan, WorldPop, daftar tempat, artikel, lalu model.
3. Daftar kamera CCTV: `python scripts\cctv.py`.

Di panduan, `/mnt/e/webgis-indonesia` hanyalah contoh; ganti dengan lokasi folder Anda.

## Mengirim perubahan

1. Untuk perubahan besar, buka *issue* dulu supaya tidak dikerjakan dua orang.
2. *Fork*, buat cabang, lalu kirim *pull request* yang berisi satu perubahan.
3. Jelaskan apa yang diubah dan bagaimana Anda mengujinya. Kalau menyentuh chat, jalankan `python scripts\uji_chat.py` (angka yang diharapkan mengikuti data Anda).

## Menambah layanan warga

Tambahkan berkas di `catatan/` (baris pertama judul `# Layanan: ...`, isi pendek, lalu `Sumber: <halaman resmi>`), tambahkan polanya di `LAYANAN` (`app/pengetahuan.py`), lalu jalankan `python scripts\indeks.py`. Nomor dan syarat harus dicocokkan dengan halaman resmi, disertai tanggal diperiksa.

## Aturan

- Jangan unggah data, model, berkas `.env`, kunci, password, atau catatan pertanyaan pengguna (`data/belajar/`).
- Jangan unggah daftar alamat siaran CCTV. Fitur CCTV hanya menampilkan siaran; **tidak ada pembacaan pelat nomor, pengenalan wajah, atau penyimpanan gambar**.
- Sumber data baru harus disebut beserta lisensinya.
- Angka yang tampil harus berasal dari data, bukan karangan model. Sertakan sumber dan cara hitungnya.
- Aplikasi ini belum punya login. Baca [KEAMANAN.md](KEAMANAN.md) sebelum membukanya ke jaringan.

## Yang bisa dibantu

- Mempercepat jawaban model.
- Peta rawan banjir dan jadwal kereta dari sumber yang izin pakainya jelas.
- Login dan antrean untuk pemakaian lebih dari satu orang.
- Validasi jangkauan jalan kaki di lapangan.

## Sumber data dan atribusi

Peta dan fasilitas: © kontributor OpenStreetMap (ODbL). Penduduk: WorldPop (CC BY 4.0). Artikel: Wikipedia bahasa Indonesia (CC BY-SA 4.0). Cuaca dan gempa: BMKG. Halte dan rute: GTFS Static Transjakarta © PT Transportasi Jakarta (CC BY 4.0). Genangan, jalur sepeda, cagar budaya, dan wisata: Jakarta Satu, Pemprov DKI (syaratnya melarang penyalinan tanpa izin tertulis; datanya jangan diunggah). Curah hujan: Posko Banjir DSDA Jakarta. Kualitas udara: stasiun DLH lewat Jakarta Satu; cadangannya CAMS lewat Open-Meteo (CC BY 4.0).
