#!/usr/bin/env bash
# =============================================================================
# Path B — bring up the whole stack with individual `docker run` commands.
#
# This does by hand exactly what Compose does for you, so you can SEE the
# moving parts: one user-defined bridge network, then each container attached
# to it with an explicit --name (which becomes its DNS hostname).
#
# Run from the project root:  bash deploy/manual/up.sh
# Tear down with:             bash deploy/manual/down.sh
# =============================================================================
set -euo pipefail

# Load env vars (POSTGRES_*, RABBITMQ_*, etc.)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
set -a
# shellcheck disable=SC1091
source .env 2>/dev/null || source .env.example
set +a

NET=appnet

echo "==> 1. Create the user-defined bridge network (idempotent)"
docker network inspect "$NET" >/dev/null 2>&1 || docker network create "$NET"

echo "==> 2. Build the application images"
docker build -t crud/api    ./api
docker build -t crud/worker ./worker
docker build -t crud/web    ./web
docker build -t crud/edge   ./nginx

echo "==> 3. Backing services"

echo "    - postgres"
docker rm -f postgres >/dev/null 2>&1 || true
docker run -d --name postgres --network "$NET" \
  -e POSTGRES_DB="${POSTGRES_DB}" \
  -e POSTGRES_USER="${POSTGRES_USER}" \
  -e POSTGRES_PASSWORD="${POSTGRES_PASSWORD}" \
  -v pgdata:/var/lib/postgresql/data \
  --health-cmd="pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}" \
  --health-interval=5s --health-retries=10 \
  postgres:16-alpine

echo "    - memcached"
docker rm -f memcached >/dev/null 2>&1 || true
docker run -d --name memcached --network "$NET" \
  memcached:1.6-alpine -m 64

echo "    - rabbitmq (management UI on :15672)"
docker rm -f rabbitmq >/dev/null 2>&1 || true
docker run -d --name rabbitmq --network "$NET" \
  -e RABBITMQ_DEFAULT_USER="${RABBITMQ_USER}" \
  -e RABBITMQ_DEFAULT_PASS="${RABBITMQ_PASSWORD}" \
  -p 15672:15672 \
  -v rabbitmqdata:/var/lib/rabbitmq \
  --health-cmd="rabbitmq-diagnostics -q ping" \
  --health-interval=10s --health-retries=10 \
  rabbitmq:3.13-management-alpine

echo "==> 4. Wait for Postgres and RabbitMQ to report healthy"
for svc in postgres rabbitmq; do
  printf "    waiting for %s " "$svc"
  for _ in $(seq 1 30); do
    status=$(docker inspect -f '{{.State.Health.Status}}' "$svc" 2>/dev/null || echo starting)
    if [ "$status" = "healthy" ]; then echo "✓"; break; fi
    printf "."
    sleep 2
  done
done

echo "==> 5. Application services (share the same env via --env-file)"

echo "    - api (runs migrations on start)"
docker rm -f api >/dev/null 2>&1 || true
docker run -d --name api --network "$NET" \
  --env-file .env \
  crud/api

echo "    - worker"
docker rm -f worker >/dev/null 2>&1 || true
docker run -d --name worker --network "$NET" \
  --env-file .env \
  --restart unless-stopped \
  crud/worker

echo "    - web (static SPA + internal nginx)"
docker rm -f web >/dev/null 2>&1 || true
docker run -d --name web --network "$NET" \
  crud/web

echo "    - edge (public reverse proxy on :80)"
docker rm -f edge >/dev/null 2>&1 || true
docker run -d --name edge --network "$NET" \
  -p 80:80 \
  crud/edge

echo
echo "==> Done. Containers on network '$NET':"
docker ps --filter "network=$NET" --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
echo
echo "Open:   http://<vm-ip>/         (app)"
echo "        http://<vm-ip>/docs     (API docs)"
echo "        http://<vm-ip>:15672    (RabbitMQ UI, ${RABBITMQ_USER}/${RABBITMQ_PASSWORD})"
