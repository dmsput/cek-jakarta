# Memasang di server publik (Oracle Always Free)

Skrip di halaman ini **belum pernah dicoba di server sungguhan** (ARM maupun HTTPS). Yang sudah dicoba di PC: isi paket data dan versi publik yang dijalankan dari paket itu.

## Yang perlu diketahui dulu

Menurut [dokumen Oracle](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm), dibaca 28 Desember 2026:

- Server gratisnya 2 OCPU ARM dan 12 GB memori, penyimpanan 200 GB, trafik keluar 10 TB per bulan.
- **Wilayah utama (home region) dipilih saat mendaftar dan tidak bisa diganti.** Yang terdekat: Batam (`ap-batam-1`) atau Singapura (`ap-singapore-1`).
- Server gratis yang menganggur bisa diambil kembali: kalau 7 hari berturut-turut pemakaian CPU, jaringan, **dan** memori semuanya di bawah 20%.
- Dengan 2 inti, jawaban yang memakai model kemungkinan jauh lebih lambat daripada di PC. Belum diukur.

## 1. Daftar dan buat server (dilakukan sendiri)

1. Daftar di https://www.oracle.com/cloud/free/ . Perlu kartu untuk verifikasi. Pilih wilayah Batam atau Singapura.
2. Buat instance: image **Ubuntu 24.04**, shape **VM.Standard.A1.Flex**, 2 OCPU, 12 GB, boot volume 50 GB.
3. Simpan kunci SSH privat yang diberikan. Jangan dikirim lewat chat atau email.
4. Catat alamat IP publiknya.
5. Di jaringan (VCN) instance itu, tambahkan *ingress rule* untuk TCP **80** dan **443** dari `0.0.0.0/0`. Port lain tidak perlu.

Kalau muncul "out of capacity", kapasitas ARM di wilayah itu sedang habis; coba lagi di lain waktu.

## 2. Nama host

HTTPS perlu nama, bukan angka IP. Pilihan gratis: `<ip-dengan-tanda-hubung>.sslip.io` (misalnya `203-0-113-5.sslip.io`, langsung jalan tanpa daftar) atau subdomain di [DuckDNS](https://www.duckdns.org).

## 3. Kemas data di PC

```powershell
wsl -d Ubuntu-24.04 --exec bash /mnt/e/webgis-indonesia/server/kemas.sh
```

Hasilnya `dist\cek-jakarta-data.tar.gz`. Isinya daftar alamat CCTV, jadi jangan disebarkan. Data Jakarta Satu dan catatan pertanyaan tidak ikut. Salin ke server:

```powershell
scp -i C:\jalur\kunci.key E:\webgis-indonesia\dist\cek-jakarta-data.tar.gz ubuntu@ALAMAT_IP:
```

## 4. Pasang di server

Masuk dengan `ssh -i C:\jalur\kunci.key ubuntu@ALAMAT_IP`, lalu:

```bash
git clone https://github.com/dmsput/cek-jakarta.git
cd cek-jakarta
sudo bash server/pasang.sh NAMA_HOST ~/cek-jakarta-data.tar.gz
sudo docker compose logs -f app   # tunggu "model siap"
```

Skrip memasang Docker, membuka port 80 dan 443, mengunduh model (2,7 GB, diperiksa sidiknya), menulis `.env` dengan `UMUM=1`, lalu menyalakan semuanya.

## 5. Periksa sebelum disebarkan

Dari HP dengan data seluler:

- `https://NAMA_HOST` menampilkan peta, dan bertanya "cuaca hari ini" dijawab.
- `https://NAMA_HOST/data/genangan.geojson` menjawab 404.
- `http://ALAMAT_IP:8000` dan `http://ALAMAT_IP:8080` tidak terbuka.

Sisa daftar periksa ada di [KEAMANAN.md](KEAMANAN.md).

## Merawat

```bash
cd ~/cek-jakarta
git pull && sudo docker compose up -d --force-recreate app   # versi baru
sudo apt-get update && sudo apt-get upgrade                  # pembaruan sistem
sudo docker compose down                                     # berhenti
```
