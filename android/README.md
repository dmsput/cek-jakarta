# Aplikasi Android Cek Jakarta

Aplikasi kecil yang membuka Cek Jakarta di HP Android. Peta, data, dan model tetap berjalan di komputer Anda; HP menyambung lewat jaringan Wi-Fi yang sama.

Belum diuji di HP asli. Yang sudah diuji: APK berhasil dibangun, dan jalur Wi-Fi dicoba dari komputer itu sendiri.

## Yang dibutuhkan

- Windows dengan Cek Jakarta sudah jalan di `http://localhost:8000` (lihat [README utama](../README.md))
- JDK 17 atau lebih baru (`javac` bisa dipanggil), Python 3 (`py -3`), dan OpenSSL (ikut terpasang bersama Git)
- Dua berkas alat Android dari Google: [build-tools_r35_windows.zip](https://dl.google.com/android/repository/build-tools_r35_windows.zip) (57 MB) dan [platform-35_r02.zip](https://dl.google.com/android/repository/platform-35_r02.zip) (61 MB). Memakainya berarti menyetujui [lisensi Android SDK](https://developer.android.com/studio/terms)

Ekstrak kedua berkas itu ke dalam folder `android/alat/`.

## Membuat APK

Jalankan dari folder `android`:

```powershell
py -3 siapkan_wifi.py
```

```powershell
.\bangun.ps1
```

Pasang `CekJakarta.apk` di HP. Android akan meminta izin memasang dari sumber tidak dikenal.

## Memakai

1. Nyalakan Cek Jakarta di komputer.
2. Klik dua kali `Jalur Wi-Fi.bat` dan biarkan jendelanya terbuka. Kalau Windows bertanya soal firewall, izinkan hanya untuk jaringan yang dipakai.
3. Sambungkan HP ke Wi-Fi yang sama, lalu buka aplikasinya.

Kalau alamat komputer di jaringan berganti, ulangi `siapkan_wifi.py` dan `bangun.ps1`, lalu pasang ulang.

## Keamanan

- APK berisi alamat komputer dan kunci Anda. **Jangan dibagikan.**
- `siapkan_wifi.py` membuat sertifikat dan kunci sendiri di komputer Anda; keduanya tidak ikut git.
- Jalur Wi-Fi hanya meneruskan permintaan yang membawa kunci itu. Aplikasi web tetap hanya mendengar di `localhost`.
- Simpan `kunci.jks` dan `kunci.sandi`, supaya versi baru bisa dipasang menimpa yang lama.
- Kalau komputer atau jaringannya milik kantor, minta izin dulu.
