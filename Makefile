# Triviadle — common commands. Backend lives in apps/backend.
BACKEND := apps/backend

.PHONY: help up down logs build test test-local migrate seed openapi lint fmt shell psql

help:
	@echo "Triviadle backend — make targets:"
	@echo "  up         docker compose up (Postgres + seeded API on :8000)"
	@echo "  down       stop the stack"
	@echo "  logs       tail API logs"
	@echo "  build      build the backend image"
	@echo "  test       run pytest inside the api container"
	@echo "  test-local run pytest locally against SQLite (no docker needed)"
	@echo "  migrate    alembic upgrade head (in the api container)"
	@echo "  seed       run the seed loader (in the api container)"
	@echo "  openapi    regenerate apps/backend/openapi.json"
	@echo "  lint       ruff check"
	@echo "  psql       open a psql shell in the db container"

up:
	docker compose up --build

down:
	docker compose down

logs:
	docker compose logs -f api

build:
	docker compose build

# Integration tests run against a throwaway SQLite DB inside the container image.
test:
	docker compose run --rm -e DATABASE_URL=sqlite+pysqlite:///:memory: api pytest

test-local:
	cd $(BACKEND) && DATABASE_URL=sqlite+pysqlite:///:memory: pytest

migrate:
	docker compose run --rm api alembic upgrade head

seed:
	docker compose run --rm api python -m app.seed.loader

openapi:
	cd $(BACKEND) && python -m app.openapi

lint:
	cd $(BACKEND) && ruff check .

fmt:
	cd $(BACKEND) && ruff format .

psql:
	docker compose exec db psql -U triviadle -d triviadle
