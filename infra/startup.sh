#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update
apt-get -o DPkg::Lock::Timeout=180 install -y --no-install-recommends ca-certificates curl
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
chmod a+r /etc/apt/keyrings/docker.asc
. /etc/os-release
cat > /etc/apt/sources.list.d/docker.sources <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: ${UBUNTU_CODENAME:-$VERSION_CODENAME}
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF
apt-get -o DPkg::Lock::Timeout=180 update
docker_packages=(docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin)
apt-get -o DPkg::Lock::Timeout=180 --download-only install -y --no-install-recommends "${docker_packages[@]}"
docker_conflicts=$(dpkg-query -W -f='${binary:Package} ${db:Status-Abbrev}\n' docker.io docker-compose-v2 containerd runc 2>/dev/null | awk '$2 == "ii" {print $1}') || true
if [ -n "$docker_conflicts" ]; then
    systemctl stop docker.service docker.socket
    apt-get -o DPkg::Lock::Timeout=180 remove -y $docker_conflicts
fi
apt-get -o DPkg::Lock::Timeout=180 -o Dpkg::Options::=--force-confold install -y --no-install-recommends "${docker_packages[@]}"
systemctl daemon-reload
systemctl reset-failed docker.service docker.socket
systemctl enable --now docker
docker info > /dev/null
install -d -m 0755 /opt/quantic-rag
install -d -m 0700 /etc/quantic-rag/secrets
printf '%s\n' 'Quantic Docker host ready.'
