#!/usr/bin/env bash
# Kemas data yang dibutuhkan server publik. Jalankan di PC, di dalam Ubuntu:
#   bash /mnt/e/webgis-indonesia/server/kemas.sh
# Hanya berkas di daftar ini yang dibawa: data Jakarta Satu, catatan pertanyaan, dan model tidak ikut.
set -euo pipefail
cd "$(dirname "$0")/.."

VALHALLA=ghcr.io/valhalla/valhalla@sha256:c7a184aeb58597a24dd9443f4df14b93dc67dcddb1efb12cc16b5a1af555f357
ISI=(data/hasil/{penduduk,wilayah,hijau,stasiun,tempat,pola}.json data/hasil/pengetahuan.sqlite
     web/data/{halte,hijau,jangkauan,kecamatan}.geojson web/data/cctv.json
     web/data/publik/{cagar_budaya,wisata}.geojson)

for b in "${ISI[@]}"; do
  [ -f "$b" ] || { echo "belum ada: $b (lihat README.md)"; exit 1; }
done

mkdir -p dist
docker run --rm --network none -v webgis_valhalla:/graf:ro -v "$PWD/dist:/keluar" --entrypoint tar "$VALHALLA" \
  -cf /keluar/graf.tar -C /graf valhalla.json tiles
tar -czf dist/cek-jakarta-data.tar.gz "${ISI[@]}" -C dist graf.tar
rm dist/graf.tar
du -h dist/cek-jakarta-data.tar.gz
echo "Berkas ini memuat daftar alamat CCTV: salin ke server Anda saja, jangan disebarkan."
