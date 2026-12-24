# Memasang WSL dan Docker di drive E:

Docker dipasang **di dalam Ubuntu (Docker Engine)**, bukan Docker Desktop. Dengan begitu image dan volume Docker ikut tersimpan di disk Ubuntu di `E:\wsl\Ubuntu`.

## 1. Pasang WSL (PowerShell sebagai Administrator)

```powershell
wsl --install --no-distribution
```

Setelah selesai, **restart PC**.

## 2. Pasang Ubuntu ke E: (PowerShell biasa)

```powershell
wsl --install Ubuntu-24.04 --location E:\wsl\Ubuntu
```

Ubuntu akan meminta nama pengguna dan password baru. Simpan sendiri, jangan dikirim lewat chat.

Kalau nama distribusinya ditolak, lihat daftar yang tersedia:

```powershell
wsl --list --online
```

## 3. Pasang Docker (di dalam Ubuntu)

```text
bash /mnt/e/webgis-indonesia/scripts/pasang_docker.sh
```

Skrip meminta password Ubuntu Anda untuk `sudo`.

## 4. Periksa (di terminal Ubuntu yang baru dibuka)

```text
docker compose version
```

## Catatan

- Container hanya boleh dihubungkan ke `/mnt/e/webgis-indonesia`, **jangan** ke `/mnt/e` seluruhnya.
- Data yang sering dibaca-tulis (graf jalan, database) disimpan di volume Docker, bukan di `/mnt/e`, supaya lebih cepat.
- WSL secara bawaan hanya memakai sebagian RAM. Batasnya diatur nanti kalau pembangunan graf jalan ternyata kehabisan memori.

Rujukan: [perintah WSL](https://learn.microsoft.com/en-us/windows/wsl/basic-commands), [Docker di Ubuntu](https://docs.docker.com/engine/install/ubuntu/)
