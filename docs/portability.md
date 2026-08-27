# Portability guardrails (OPS-024)

The free-tier stack (Render + Neon + Cloudflare R2) and the eventual AWS stack
(ECS Fargate arm64 + RDS + S3) must differ by **configuration, not code**. These
four rules keep that true. `scripts/check-portability.sh` enforces them in
pre-commit and CI; break one and the build fails with a pointer to the fix.

### 1. Plain Postgres only — no host-locked features
Neon and RDS both run vanilla Postgres, but each managed provider disables or
differs on extensions. So the schema uses **generic SQLAlchemy types**
(no `dialects.postgresql` `JSONB`/`UUID`/`ARRAY`), **Python-side defaults**, and
**zero `CREATE EXTENSION`**. Tests run on SQLite precisely because a schema that
survives SQLite → Postgres will survive Postgres → Postgres anywhere.

### 2. One Dockerfile per service
Each service has exactly one multi-stage, multi-arch (`amd64` + `arm64`),
non-root Dockerfile. The image Render builds is byte-for-byte the artifact
Fargate Graviton runs — CI builds both arches on every PR to prove it.

### 3. 12-factor config
Every setting is an environment variable (`apps/backend/app/config.py`); the
only credentials in the repo are the throwaway `triviadle:triviadle` dev
defaults. No real connection string or secret is ever committed — they live in
GitHub Actions secrets and provider dashboards.

### 4. Object storage through the S3-compatible seam
All blob access goes through `apps/backend/app/storage.py`, which reads
`STORAGE_ENDPOINT_URL`. Cloudflare R2 today, AWS S3 later — the difference is one
env var. Nothing hardcodes an AWS endpoint, and nothing calls `boto3` outside
that module (the guardrail enforces both).

---

Run them anytime:
```bash
make portability      # or: ./scripts/check-portability.sh
```
