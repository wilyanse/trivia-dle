# Triviadle Backend (FastAPI)

Phase-0 backend for Triviadle — a daily trivia × Wordle game. Server-authoritative
grading, local email/password + JWT auth, guest play, stats/streaks, and a seeded
daily puzzle that rolls over at **00:00 UTC**.

Implements tickets **BE-001 … BE-010** (see the repo `README.md` tracker).

## Quick start (Docker — recommended)

From the **repo root**:

```bash
docker compose up --build
```

This boots Postgres + the API, runs migrations, seeds content, and serves a fully
playable API at <http://localhost:8000>. Interactive docs: <http://localhost:8000/api/docs>.

Verify:

```bash
curl -s localhost:8000/health
```

## Quick start (local, no Docker)

Requires Python 3.11+ and a Postgres you can point at (or SQLite for a quick spin).

```bash
cd apps/backend
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env                      # then edit DATABASE_URL / JWT_SECRET

# Postgres:
alembic upgrade head
python -m app.seed.loader
uvicorn app.main:app --reload

# …or a zero-setup SQLite spin:
DATABASE_URL="sqlite+pysqlite:///./dev.db" python -c "from app.db import Base,engine; import app.models; Base.metadata.create_all(engine)"
DATABASE_URL="sqlite+pysqlite:///./dev.db" python -m app.seed.loader
DATABASE_URL="sqlite+pysqlite:///./dev.db" uvicorn app.main:app --reload
```

## Tests

```bash
make test-local           # pytest against in-memory SQLite (no daemon needed)
make test                 # pytest inside the api container
```

The match-engine and grading tests mirror the reference case:
`"The Great Barrier Reef"` → core `GREATBARRIERREEF`, lens `[5, 7, 4]`.

## API surface

Everything is mounted under `/api`. The OpenAPI schema is published to
[`openapi.json`](./openapi.json) (regenerate with `make openapi`).

| Method & path | Purpose |
|---|---|
| `GET /api/daily` | Today's puzzle state for the caller. Never returns the answer while in progress. Structure (word count / lens / templates) is revealed only **after** guess 1. Optional auth. |
| `POST /api/daily/guess` | Submit a guess. Returns per-letter states, word-level share cells, unlocked clues, remaining guesses, and status. Reveals the answer only on terminal status. **Requires auth** (guest token is fine). Rate-limited. |
| `POST /api/auth/guest` | Issue an anonymous guest identity (play without signing up). |
| `POST /api/auth/signup` | Create an account. With a guest token, upgrades that guest **in place** (history carries over). |
| `POST /api/auth/login` | Email/password → JWT access + refresh. |
| `POST /api/auth/refresh` | Exchange a refresh token for a new pair. |
| `POST /api/auth/merge` | Merge a guest's history into the authenticated account. |
| `GET /api/stats` | played, win %, current/max streak, guess distribution. Requires auth. |
| `GET /health`, `GET /api/health` | Liveness. |

### The game mechanic (server-authoritative)

- **Guess 1** is free-form with fuzzy / synonym tolerance (typos + curated aliases).
  No per-letter feedback. A correct guess 1 wins immediately.
- **Guesses 2–5** are length-locked to the answer's **core letters**. The leading
  article (`the`/`a`/`an`), spaces, digits and punctuation are pre-filled tiles —
  never typed, never judged. Matching is case-insensitive and accent-folded.
- Grading is the classic **two-pass Wordle** algorithm per letter:
  `LetterState = correct | present | absent`. The share row collapses each word to
  `WordCell = g | y | x` (spoiler-free).
- **Clues** unlock progressively: clue 1 on guess 3, clue 2 on guess 4, clue 3 on
  guess 5.
- **5 guesses** max; loss reveals the answer.

## Configuration (12-factor)

All config is environment-driven — see [`.env.example`](./.env.example). Notable:
`DATABASE_URL` (plain Postgres; Neon-compatible, no extensions), `JWT_SECRET`,
`MIN_GUESS_INTERVAL_MS`, `MAX_GUESSES_PER_MINUTE`, `SEED_ON_STARTUP`, `OTDB_FETCH`.

## Content & attribution

Seed content is bundled for fully-offline boot:

- **Curated** hand-written questions with three progressive clues each
  (`app/seed/data/curated.json`).
- **Open Trivia DB** snapshot (`app/seed/data/otdb_snapshot.json`) — **CC BY-SA 4.0**;
  attribution and license are preserved on every imported row. Set `OTDB_FETCH=true`
  to additionally top up from the live OpenTDB API when networking is allowed.

## Migrations

Alembic; the DB URL comes from app settings (not `alembic.ini`).

```bash
alembic upgrade head           # apply
alembic revision -m "message"  # new revision (autogenerate compares to models)
```

## Layout

```
app/
  main.py            FastAPI app, CORS, router mounts, OpenAPI at /api/openapi.json
  config.py          pydantic-settings (env only)
  db.py  models.py   SQLAlchemy engine/session + schema
  security.py        argon2 hashing + JWT
  deps.py            auth (required/optional) + rate limiter deps
  game/              normalize · grading · match · selector  (the REFERENCE mechanic)
  services/          game session orchestration · stats/streaks
  routers/           daily · auth · stats · health
  seed/              loader + bundled data (curated + OTDB snapshot)
alembic/             migrations
tests/               pure logic + API/auth/stats (SQLite-backed)
```
