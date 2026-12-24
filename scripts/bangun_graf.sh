#!/usr/bin/env bash
# Potong peta Jawa ke Jabodetabek, lalu bangun graf jalan Valhalla di volume Docker.
# Jalankan di dalam Ubuntu:  bash /mnt/e/webgis-indonesia/scripts/bangun_graf.sh
# Butuh data/osm/java-latest.osm.pbf (lihat README.md).
set -euo pipefail
cd "$(dirname "$0")/.."

OSM="$PWD/data/osm"
BBOX=106.55,-6.66,107.23,-5.98
VALHALLA=ghcr.io/valhalla/valhalla@sha256:c7a184aeb58597a24dd9443f4df14b93dc67dcddb1efb12cc16b5a1af555f357

if [ ! -f "$OSM/jabodetabek.osm.pbf" ]; then
  echo "== Memotong peta ke $BBOX"
  docker run --rm -v "$OSM:/d" ubuntu:24.04 sh -ec "
    apt-get update -qq
    apt-get install -y -qq --no-install-recommends osmium-tool >/dev/null
    osmium extract -b $BBOX /d/java-latest.osm.pbf -o /d/jabodetabek.osm.pbf
  "
fi

echo "== Membangun graf"
docker volume create webgis_valhalla >/dev/null
docker run --rm --network none -v "$OSM:/osm:ro" -v webgis_valhalla:/graf "$VALHALLA" sh -ec '
  rm -rf /graf/tiles
  valhalla_build_config \
    --mjolnir-tile-dir /graf/tiles \
    --mjolnir-tile-extract /graf/tiles.tar \
    --mjolnir-admin /graf/admins.sqlite \
    --mjolnir-timezone /graf/timezones.sqlite > /graf/valhalla.json
  valhalla_build_tiles -c /graf/valhalla.json /osm/jabodetabek.osm.pbf > /graf/build.log 2>&1 || { tail -30 /graf/build.log; exit 1; }
  grep -c "\[WARN\]" /graf/build.log | sed "s/^/baris peringatan: /" || true
  du -sh /graf/tiles
'
echo "== Selesai"
