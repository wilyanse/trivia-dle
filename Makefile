# Triviadle — common commands. Backend lives in apps/backend.
# Tooling: uv (Python), npm (TS workspaces), docker compose (local stack).
BACKEND := apps/backend

.PHONY: help up down logs build test test-local migrate seed openapi lint fmt shell psql \
        install install-backend install-node hooks precommit check portability deploy-migrate

help:
	@echo "Triviadle — make targets:"
	@echo ""
	@echo "  Local stack:"
	@echo "    up         docker compose up (Postgres + seeded API on :8000)"
	@echo "    down       stop the stack"
	@echo "    logs       tail API logs"
	@echo "    build      build the backend image"
	@echo "    psql       open a psql shell in the db container"
	@echo ""
	@echo "  Dev setup:"
	@echo "    install    set up backend (uv) + node (npm) toolchains"
	@echo "    hooks      install pre-commit git hooks"
	@echo ""
	@echo "  Quality:"
	@echo "    test       run pytest inside the api container"
	@echo "    test-local run pytest locally against SQLite (no docker needed)"
	@echo "    lint       ruff check (backend)"
	@echo "    fmt        ruff format (backend)"
	@echo "    portability  run OPS-024 portability guardrails"
	@echo "    precommit  run all pre-commit hooks on all files"
	@echo "    check      lint + portability + test-local (what CI runs)"
	@echo ""
	@echo "  Content / API:"
	@echo "    migrate    alembic upgrade head (in the api container)"
	@echo "    seed       run the seed loader (in the api container)"
	@echo "    openapi    regenerate apps/backend/openapi.json"
	@echo ""
	@echo "  Deploy:"
	@echo "    deploy-migrate  alembic upgrade head against \$$DATABASE_URL (Neon)"

# --- Local stack -----------------------------------------------------------
up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api

build:
	docker compose build

psql:
	docker compose exec db psql -U triviadle -d triviadle

# --- Dev setup -------------------------------------------------------------
# uv makes the Python env reproducible without a global pip. Falls back to pip
# with a clear message if uv isn't installed.
install: install-backend install-node

install-backend:
	@command -v uv >/dev/null 2>&1 || { echo "uv not found — install: https://docs.astral.sh/uv/  (or: pip install -e '$(BACKEND)[dev]')"; exit 1; }
	cd $(BACKEND) && uv venv && uv pip install -e ".[dev]"

install-node:
	@command -v npm >/dev/null 2>&1 || { echo "npm not found — install Node 20+ (see .nvmrc); skipping node deps"; exit 0; }
	npm install

hooks:
	@command -v pre-commit >/dev/null 2>&1 || { echo "pre-commit not found — install: pipx install pre-commit"; exit 1; }
	pre-commit install

# --- Quality ---------------------------------------------------------------
# Integration tests run against a throwaway in-memory SQLite DB.
test:
	docker compose run --rm -e DATABASE_URL=sqlite+pysqlite:///:memory: api pytest

test-local:
	cd $(BACKEND) && DATABASE_URL=sqlite+pysqlite:///:memory: pytest

lint:
	cd $(BACKEND) && ruff check .

fmt:
	cd $(BACKEND) && ruff format .

portability:
	./scripts/check-portability.sh

precommit:
	pre-commit run --all-files

check: lint portability test-local

# --- Content / API ---------------------------------------------------------
migrate:
	docker compose run --rm api alembic upgrade head

seed:
	docker compose run --rm api python -m app.seed.loader

openapi:
	cd $(BACKEND) && python -m app.openapi

# --- Deploy ----------------------------------------------------------------
# Run migrations against a remote Postgres (e.g. Neon). Requires DATABASE_URL.
deploy-migrate:
	@test -n "$(DATABASE_URL)" || { echo "DATABASE_URL is required (Neon connection string)"; exit 1; }
	cd $(BACKEND) && alembic upgrade head
