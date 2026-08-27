#!/usr/bin/env bash
# OPS-024 — portability guardrails.
#
# Keeps the app cloud-portable so the free-tier stack (Render + Neon + R2) can
# migrate to AWS (ECS Fargate arm64 + RDS + S3) as a *config* swap, not a rewrite:
#
#   1. Plain Postgres only — no host-locked extensions or Postgres-only types.
#      (Neon and RDS both run vanilla Postgres; extensions are the usual trap.)
#   2. One Dockerfile per service — a single portable image per service, so the
#      same artifact runs on Render now and Fargate later.
#   3. 12-factor config — no connection strings / secrets hardcoded in source.
#   4. Object storage via the S3-compatible abstraction — no hardcoded AWS
#      endpoints, so R2 <-> S3 is an env change (STORAGE_ENDPOINT_URL).
#
# Pure grep; no dependencies. Exits non-zero on the first category with findings.
set -euo pipefail

cd "$(dirname "$0")/.."

fail=0
note() { printf '  \033[31m✗\033[0m %s\n' "$1"; fail=1; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }

# Recursive grep that ignores binary files (e.g. .pyc) and generated/vendor dirs,
# so bytecode caches and virtualenvs never trip a source guardrail.
scan() { grep -RIniE --exclude-dir=__pycache__ --exclude-dir=.venv \
              --exclude-dir=node_modules --exclude-dir=.git "$@"; }

echo "OPS-024 portability guardrails"

# --- 1. Plain Postgres only ------------------------------------------------
# Scan migrations + models for extension use and Postgres-only constructs.
PG_SCAN_PATHS="apps/backend/alembic apps/backend/app/models.py"
if scan 'create[[:space:]]+extension|op\.execute\([^)]*extension' $PG_SCAN_PATHS 2>/dev/null | grep -vq '^$'; then
  note "Postgres extension detected (CREATE EXTENSION) — Neon/RDS-unsafe. Use plain SQL."
  scan 'create[[:space:]]+extension' $PG_SCAN_PATHS 2>/dev/null | sed 's/^/      /'
else
  ok "no Postgres extensions"
fi

# Postgres-only dialect types couple the schema to one engine. We intentionally
# use generic JSON (not JSONB) and Python-side UUID/defaults per the schema decision.
if scan 'from[[:space:]]+sqlalchemy\.dialects\.postgresql|dialects\.postgresql\.(JSONB|UUID|ARRAY)' $PG_SCAN_PATHS 2>/dev/null | grep -vq '^$'; then
  note "Postgres-only dialect type (JSONB/UUID/ARRAY) — use generic SQLAlchemy types."
  scan 'dialects\.postgresql' $PG_SCAN_PATHS 2>/dev/null | sed 's/^/      /'
else
  ok "no Postgres-only dialect types (generic types only)"
fi

# --- 2. One Dockerfile per service -----------------------------------------
for svc in apps/backend services/pipeline; do
  [ -d "$svc" ] || continue
  count=$(find "$svc" -maxdepth 2 -iname 'Dockerfile' | wc -l | tr -d ' ')
  if [ "$count" -gt 1 ]; then
    note "$svc has $count Dockerfiles — expected exactly one portable image per service."
  else
    ok "$svc: $count Dockerfile"
  fi
done

# --- 3. 12-factor config (no hardcoded secrets/DSNs in source) -------------
# Allow the dev-only defaults in config.py / .env.example / compose; flag DSNs
# with a real-looking password embedded elsewhere in the Python source.
if scan 'postg(res|resql)(\+[a-z0-9]+)?://[^:@/[:space:]]+:[^@/[:space:]]+@' \
      apps/backend/app 2>/dev/null \
      | grep -viE 'config\.py|triviadle:triviadle@' | grep -vq '^$'; then
  note "Hardcoded Postgres DSN with credentials in source — move to env (12-factor)."
  scan 'postgres.*://[^:@/[:space:]]+:[^@/[:space:]]+@' apps/backend/app 2>/dev/null \
    | grep -viE 'config\.py|triviadle:triviadle@' | sed 's/^/      /'
else
  ok "no hardcoded credentialed DSNs in source"
fi

# --- 4. Object storage via the S3-compatible abstraction -------------------
# boto3 clients must not hardcode an AWS endpoint; the abstraction reads
# STORAGE_ENDPOINT_URL so R2/MinIO/S3 differ only by config.
if scan 'boto3\.(client|resource)\(' apps/backend/app 2>/dev/null \
     | grep -viE 'storage\.py' | grep -vq '^$'; then
  note "Direct boto3 client outside app/storage.py — route object storage through the abstraction."
  scan 'boto3\.(client|resource)\(' apps/backend/app 2>/dev/null \
    | grep -viE 'storage\.py' | sed 's/^/      /'
else
  ok "object storage goes through app/storage.py (endpoint-configurable)"
fi
if scan 'https?://s3[.-][a-z0-9-]*\.amazonaws\.com' apps/backend/app 2>/dev/null | grep -vq '^$'; then
  note "Hardcoded AWS S3 endpoint — use STORAGE_ENDPOINT_URL so R2<->S3 is a config swap."
else
  ok "no hardcoded AWS S3 endpoints"
fi

echo
if [ "$fail" -ne 0 ]; then
  echo "portability guardrails FAILED — see ✗ above."
  exit 1
fi
echo "portability guardrails passed."
