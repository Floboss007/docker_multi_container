#!/usr/bin/env bash
# Tear down the manual (Path B) deployment.
#   bash deploy/manual/down.sh          # stop + remove containers
#   bash deploy/manual/down.sh --purge  # also remove the network and volumes
set -euo pipefail

NET=appnet
CONTAINERS=(edge web worker api rabbitmq memcached postgres)

echo "==> Removing containers"
for c in "${CONTAINERS[@]}"; do
  docker rm -f "$c" >/dev/null 2>&1 && echo "    removed $c" || true
done

if [ "${1:-}" = "--purge" ]; then
  echo "==> Removing network"
  docker network rm "$NET" >/dev/null 2>&1 && echo "    removed network $NET" || true
  echo "==> Removing volumes"
  docker volume rm pgdata rabbitmqdata >/dev/null 2>&1 && echo "    removed volumes" || true
fi

echo "==> Done."
