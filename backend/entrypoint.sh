#!/bin/sh
set -eu

attempts=0
until alembic upgrade head; do
  attempts=$((attempts + 1))
  if [ "$attempts" -ge 15 ]; then
    echo "database migrations failed" >&2
    exit 1
  fi
  echo "waiting for the database..."
  sleep 2
done

python -m app.seed

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
