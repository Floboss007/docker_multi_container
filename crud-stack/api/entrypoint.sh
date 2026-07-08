#!/usr/bin/env bash

set -euo pipefail

PG_HOST="${POSTGRES_HOST:-postgres}"
PG_PORT="${POSTGRES_PORT:-5432}"

echo "[entrypoint] waiting for Postgres at ${PG_HOST}:${PG_PORT} ..."
for i in $(seq 1 60); do
  if python -c "import socket,sys; s=socket.socket(); s.settimeout(2)
try:
    s.connect(('${PG_HOST}', ${PG_PORT})); s.close()
except Exception: sys.exit(1)" 2>/dev/null; then
    echo "[entrypoint] Postgres is reachable."
    break
  fi
  echo "[entrypoint]   ...retry ${i}/60"
  sleep 2
  if [ "${i}" -eq 60 ]; then
    echo "[entrypoint] Postgres never became reachable; exiting." >&2
    exit 1
  fi
done

echo "[entrypoint] running database migrations ..."
alembic upgrade head

echo "[entrypoint] starting API server ..."
exec gunicorn app.main:app \
  --workers "${WEB_CONCURRENCY:-2}" \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
