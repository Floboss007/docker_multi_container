#!/usr/bin/env bash
set -euo pipefail

echo "==> [1/6] Waiting for any other apt/dpkg process to finish (e.g. unattended-upgrades on first boot)"
while fuser /var/lib/dpkg/lock-frontend /var/lib/dpkg/lock /var/lib/apt/lists/lock >/dev/null 2>&1; do
  echo "    apt/dpkg is locked by another process, waiting 5s..."
  sleep 5
done

echo "==> [2/6] Updating apt and installing prerequisites"
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y ca-certificates curl gnupg lsb-release

echo "==> [3/7] Removing any conflicting old Docker packages"
for pkg in docker.io docker-doc docker-compose docker-compose-v2 podman-docker containerd runc; do
  apt-get remove -y "$pkg" 2>/dev/null || true
done

echo "==> [4/7] Adding Docker's official GPG key and apt repository"
install -m 0755 -d /etc/apt/keyrings
if [ ! -f /etc/apt/keyrings/docker.asc ]; then
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  chmod a+r /etc/apt/keyrings/docker.asc
fi

tee /etc/apt/sources.list.d/docker.sources > /dev/null <<EOF
Types: deb
URIs: https://download.docker.com/linux/ubuntu
Suites: $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}")
Components: stable
Architectures: $(dpkg --print-architecture)
Signed-By: /etc/apt/keyrings/docker.asc
EOF

echo "==> [5/7] Installing Docker Engine, CLI, containerd, Buildx & Compose plugin"
apt-get update -y
apt-get install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin

echo "==> [6/7] Enabling and starting the Docker service"
systemctl enable docker
systemctl start docker

echo "==> [7/7] Adding 'vagrant' user to the docker group (run docker without sudo)"
usermod -aG docker vagrant || true

echo "==> Verifying installation"
docker --version
docker compose version

echo "==> Docker provisioning complete."
echo "    NOTE: the 'vagrant' user's docker-group membership takes effect on"
echo "    next login. Vagrant's 'always' provisioner and 'vagrant ssh' give you"
echo "    a fresh session, so 'docker ps' will work without sudo."
