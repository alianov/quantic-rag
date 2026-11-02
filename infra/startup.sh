#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=180 update
apt-get -o DPkg::Lock::Timeout=180 install -y --no-install-recommends docker.io docker-compose-v2 ca-certificates
systemctl enable --now docker
install -d -m 0755 /opt/quantic-rag
install -d -m 0700 /etc/quantic-rag/secrets
printf '%s\n' 'Quantic Docker host ready.'
