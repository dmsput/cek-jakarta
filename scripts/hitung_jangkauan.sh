#!/usr/bin/env bash
# Hitung isochrone dari titik halte memakai graf yang sudah dibangun.
# Argumen: jenis layanan (bawaan BRT) atau "semua".
# Jalankan di dalam Ubuntu:  bash /mnt/e/webgis-indonesia/scripts/hitung_jangkauan.sh
# Tidak ada port yang dibuka; container berjalan tanpa jaringan.
set -euo pipefail
cd "$(dirname "$0")/.."

VALHALLA=ghcr.io/valhalla/valhalla@sha256:c7a184aeb58597a24dd9443f4df14b93dc67dcddb1efb12cc16b5a1af555f357
mkdir -p data/hasil
JENIS="${1:-BRT}"
KELUARAN="isochrone_$(echo "$JENIS" | tr 'A-Z ' 'a-z_').geojson"

docker run --rm --network none \
  -v webgis_valhalla:/graf:ro \
  -v "$PWD/scripts:/skrip:ro" \
  -v "$PWD/web/data:/masuk:ro" \
  -v "$PWD/data/hasil:/hasil" \
  "$VALHALLA" python3 -B /skrip/jangkauan.py /masuk/halte.geojson "/hasil/$KELUARAN" "$JENIS"
