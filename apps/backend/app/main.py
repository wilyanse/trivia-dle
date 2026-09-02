"""FastAPI application entrypoint (BE-001).

Mounts the API under /api, configures CORS + structured logging, and exposes the
OpenAPI schema (also dumped to apps/backend/openapi.json via `python -m app.openapi`).
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import get_settings
from .logging_config import configure_logging
from .routers import admin, auth, daily, health, practice, profile, stats, topics

configure_logging()
logger = logging.getLogger("triviadle")

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=__version__,
    description=(
        "Triviadle — a daily trivia x Wordle game. Grading is server-authoritative; "
        "the answer's letters are never sent to the client until the game is over."
    ),
    openapi_url="/api/openapi.json",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

# Auth is bearer-token (Authorization header), not cookies, so CORS credentials are
# unnecessary. Keeping allow_credentials=False lets the permissive "*" dev default stay
# safe: the browser will not attach cookies cross-origin, and the wildcard-origin +
# credentials footgun (unsafe, and rejected by browsers anyway) cannot arise even if a
# prod deploy ships with CORS_ORIGINS unset.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health at root and under /api for convenience behind the CDN.
app.include_router(health.router)
app.include_router(health.router, prefix="/api")
app.include_router(daily.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(stats.router, prefix="/api")
app.include_router(practice.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(topics.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.on_event("startup")
def _log_startup() -> None:
    logger.info(
        "triviadle_startup",
        extra={"environment": settings.environment, "version": __version__},
    )
