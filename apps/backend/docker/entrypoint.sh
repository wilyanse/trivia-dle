#!/usr/bin/env sh
# Wait for Postgres, run migrations, seed content (idempotent), then start the API.
set -e

echo "[entrypoint] waiting for database..."
python - <<'PY'
import time
import sys
from sqlalchemy import text
from app.db import engine

for attempt in range(60):
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        print("[entrypoint] database is ready")
        break
    except Exception as exc:  # noqa: BLE001
        print(f"[entrypoint] db not ready ({attempt+1}/60): {exc}")
        time.sleep(1)
else:
    print("[entrypoint] database never became ready", file=sys.stderr)
    sys.exit(1)
PY

echo "[entrypoint] running migrations..."
alembic upgrade head

if [ "${SEED_ON_STARTUP:-true}" = "true" ]; then
  echo "[entrypoint] seeding content..."
  python -m app.seed.loader
fi

echo "[entrypoint] starting: $*"
exec "$@"
