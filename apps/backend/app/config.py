"""12-factor configuration — everything comes from the environment.

Local dev and Neon (production) both use PLAIN PostgreSQL; no host-locked
extensions are assumed anywhere in the app.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="", extra="ignore")

    app_name: str = "Triviadle API"
    environment: str = "development"

    # Plain Postgres URL (SQLAlchemy form). SQLite is accepted for local/CI test runs.
    database_url: str = "postgresql+psycopg2://triviadle:triviadle@localhost:5432/triviadle"

    # Auth / JWT
    jwt_secret: str = "dev-insecure-change-me"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 30
    refresh_token_ttl_days: int = 30
    guest_token_ttl_days: int = 90

    # CORS (comma-separated; "*" allows all — dev default)
    cors_origins: str = "*"

    # Admin write API (POST /api/admin/questions). Shared secret sent in the
    # X-Admin-Key header. Empty (the default) DISABLES the admin API entirely, so
    # it is never accidentally reachable — set ADMIN_API_KEY to turn it on.
    admin_api_key: str = ""

    # Anti-cheat / rate limiting
    min_guess_interval_ms: int = 400
    max_guesses_per_minute: int = 40

    # Seeding
    seed_on_startup: bool = True
    otdb_fetch: bool = False  # best-effort live OTDB fetch; off by default (offline-safe)
    otdb_fetch_amount: int = 40

    log_level: str = "INFO"
    log_json: bool = True

    # Object storage (OPS-024) — S3-compatible; R2 <-> S3 is an endpoint swap.
    # Leave STORAGE_ENDPOINT_URL empty to use AWS S3's default endpoint.
    # No consumer in Phase 0; the pipeline/backup features wire in via app/storage.py.
    storage_bucket: str = ""
    storage_endpoint_url: str = ""  # e.g. https://<acct>.r2.cloudflarestorage.com
    storage_region: str = "auto"  # R2 uses "auto"; AWS uses e.g. ap-southeast-1
    storage_access_key_id: str = ""
    storage_secret_access_key: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
