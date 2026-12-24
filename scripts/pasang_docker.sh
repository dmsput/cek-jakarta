#!/usr/bin/env bash
# Pasang Docker Engine di Ubuntu (WSL), mengikuti
# https://docs.docker.com/engine/install/ubuntu/
# Jalankan DI DALAM Ubuntu:  bash /mnt/e/webgis-indonesia/scripts/pasang_docker.sh
set -euo pipefail

if ! grep -qi ubuntu /etc/os-release; then
  echo "Skrip ini dijalankan di dalam Ubuntu (WSL), bukan di Windows." >&2
  exit 1
fi

# Kunci resmi Docker
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# Repositori apt Docker
sudo tee /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin

sudo docker run --rm hello-world

# Supaya bisa memakai docker tanpa sudo.
# Perlu diingat: anggota grup "docker" setara dengan root di Ubuntu ini.
sudo groupadd -f docker
sudo usermod -aG docker "$USER"

echo
echo "Selesai. Tutup terminal Ubuntu, buka lagi, lalu jalankan: docker compose version"
