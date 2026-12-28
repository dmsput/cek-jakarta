#!/usr/bin/env bash
# Pasang Cek Jakarta versi publik di server Ubuntu 24.04. Jalankan dari folder repo:
#   sudo bash server/pasang.sh <nama-host> <paket-data.tar.gz>
# Aman dijalankan ulang (misalnya untuk mengganti paket data).
set -euo pipefail

[ $# -eq 2 ] || { echo "pakai: sudo bash server/pasang.sh <nama-host> <paket-data.tar.gz>"; exit 1; }
[ "$(id -u)" = 0 ] || { echo "jalankan dengan sudo"; exit 1; }
SITUS=$1
[[ $SITUS =~ ^[A-Za-z0-9.-]+$ ]] || { echo "nama host tidak sah: $SITUS (tanpa https://)"; exit 1; }
PAKET=$(realpath "$2")
cd "$(dirname "$0")/.."

VALHALLA=ghcr.io/valhalla/valhalla@sha256:c7a184aeb58597a24dd9443f4df14b93dc67dcddb1efb12cc16b5a1af555f357
MODEL=data/model/Qwen3.5-4B-Q4_K_M.gguf
MODEL_URL=https://huggingface.co/unsloth/Qwen3.5-4B-GGUF/resolve/main/Qwen3.5-4B-Q4_K_M.gguf
MODEL_SIDIK=00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4

echo "== Membuka port 80 dan 443"
# Dilakukan sebelum Docker dipasang, supaya aturan milik Docker tidak ikut tersimpan.
for p in 80 443; do
  iptables -C INPUT -p tcp --dport "$p" -j ACCEPT 2>/dev/null || iptables -I INPUT -p tcp --dport "$p" -j ACCEPT
done
if command -v netfilter-persistent >/dev/null && ! command -v docker >/dev/null; then netfilter-persistent save; fi

echo "== Memasang Docker"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq docker.io docker-compose-v2 curl

echo "== Membuka paket data"
tar -xzf "$PAKET" --no-same-owner
mkdir -p data/model data/belajar
chmod -R u=rwX,go=rX data web
chown -R 65534:65534 data/belajar

docker volume create webgis_valhalla >/dev/null
docker run --rm --network none -v webgis_valhalla:/graf -v "$PWD:/paket:ro" --entrypoint tar "$VALHALLA" \
  -xf /paket/graf.tar -C /graf
rm graf.tar

echo "== Model bahasa (2,7 GB, sekali saja)"
if ! echo "$MODEL_SIDIK  $MODEL" | sha256sum -c --status 2>/dev/null; then
  curl --fail --location --output "$MODEL.unduh" "$MODEL_URL"
  echo "$MODEL_SIDIK  $MODEL.unduh" | sha256sum -c
  mv "$MODEL.unduh" "$MODEL"
  chmod 644 "$MODEL"
fi

printf 'UMUM=1\nHOST_TAMBAHAN=%s\nSITUS=%s\nCOMPOSE_FILE=docker-compose.yml:server/compose.yml\n' "$SITUS" "$SITUS" > .env

echo "== Menyalakan"
docker compose up -d
echo "Selesai. Chat siap setelah 'model siap' muncul:  sudo docker compose logs -f app"
echo "Alamat: https://$SITUS"
