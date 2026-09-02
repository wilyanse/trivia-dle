# Triviadle Backend (FastAPI)

Phase-0 backend for Triviadle — a daily trivia × Wordle game. Server-authoritative
grading, local email/password + JWT auth, guest play, stats/streaks, and a seeded
daily puzzle that rolls over at **00:00 UTC**.

Implements tickets **BE-001 … BE-010** plus **BE-013** (practice), **BE-015** (profile &
preferences), and **BE-016** (topic requests / voting). See the repo `README.md` tracker
and [`docs/TICKETS.md`](../../docs/TICKETS.md) for status.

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
| `POST /api/practice` · `POST /api/practice/{session_id}/guess` · `GET /api/practice/{session_id}` | Non-daily practice sessions — same grading + reveal rules as the daily, but **separate stats that never touch the daily streak**. Opaque session token; category filter + `allow_repeats` with graceful fallback. Requires an identity (guest token is fine). |
| `GET /api/me` · `PATCH /api/me` | Read/update profile: display name, `allow_repeats`, category opt-in. Auth-only (401 for anon). `PATCH` is partial and replaces the whole opt-in set when `categories` is sent. |
| `GET /api/categories` | Every seeded category with its live active-question count. Public. |
| `GET /api/topics` · `POST /api/topics` · `POST`/`DELETE /api/topics/{id}/vote` | Single global poll (≤5 choices): a request fuzzy-matches an existing choice (casts a vote) or creates one if there's room (else 409); 1 vote/user/option. Voting needs a **real account** (guest → 403, anon → 401); reads are public. |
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
`MIN_GUESS_INTERVAL_MS`, `MAX_GUESSES_PER_MINUTE`, `SEED_ON_STARTUP`, `OTDB_FETCH`,
`ADMIN_API_KEY` (enables the admin write API; unset = disabled),
`CORS_ORIGINS` (comma-separated allowlist; dev default `*`). CORS is **never
credentialed** — auth is bearer-token, so a wildcard origin never combines with
`access-control-allow-credentials`.

## Content & attribution

Seed content is bundled for fully-offline boot:

- **Curated** hand-written questions with three progressive clues each
  (`app/seed/data/curated.json`).
- **Open Trivia DB** snapshot (`app/seed/data/otdb_snapshot.json`) — **CC BY-SA 4.0**;
  attribution and license are preserved on every imported row. Set `OTDB_FETCH=true`
  to additionally top up from the live OpenTDB API when networking is allowed.

OTDB rows carry no authored clues, so the loader **auto-generates a three-rung
easy→hard clue ladder** for them: each rung adds new signal and none reveals the answer
before the final clue (invariant pinned by `tests/test_seed_clues.py`).

### Adding questions at runtime — the admin API

Beyond the bundled seed files, questions can be managed directly in the catalog
(`source="admin"`) over HTTP. Every endpoint requires the `X-Admin-Key` header to match
`ADMIN_API_KEY`, and **the whole surface is disabled (503) whenever `ADMIN_API_KEY` is
unset** — closed by default. Grid structure is always derived server-side from the
answer, and any omitted clue is filled from the same auto-clue ladder used for OTDB
rows, so an admin row is indistinguishable from a seeded one to the selector and grader.

| Method & path | Purpose |
| --- | --- |
| `POST /api/admin/questions` | Insert one question. |
| `POST /api/admin/questions/bulk` | Insert many; each commits independently, per-item failures reported (`207`). |
| `GET /api/admin/questions?category=&source=&active=&limit=&offset=` | List questions (newest first) — feed existing ones into a generator to avoid duplicates. |
| `PATCH /api/admin/questions/{id}` | Partial edit (deactivate, fix a clue, change the answer → structure recomputed). |
| `DELETE /api/admin/questions/{id}` | Remove a question (`204`). |
| `GET /api/admin/topics/standings?day=` | Poll standings ranked by votes **cast on that UTC day** (default: yesterday). `poll[0]` is that day's winner. |
| `PATCH /api/admin/topics/{id}` | Advance a topic's lifecycle (`queued → generating → live`). |

```bash
curl -X POST http://localhost:8000/api/admin/questions \
  -H "X-Admin-Key: $ADMIN_API_KEY" -H "Content-Type: application/json" \
  -d '{"category":"Science","question":"What force pulls objects toward Earth?","answer":"Gravity","difficulty":"easy"}'
```

#### De-duplication

Two layers guard against duplicate questions, which matters because a popular topic can
win on many days and be generated for repeatedly:

1. **Generation-time (primary):** call `GET /api/admin/questions?category=…` first and
   pass the existing questions into the generator's prompt so it avoids *semantic*
   duplicates (the same fact asked differently — only the model can catch these).
2. **Server-side backstop:** `POST` rejects (`409`) a question whose text is identical or
   near-identical (loose-normalized, small edit distance) to an existing **active**
   question **in the same category**. Set `"allow_similar": true` to override. An exact
   `(source, external_id)` clash is also a `409`; `external_id` defaults to a content hash.

#### Recurring content routine

The intended consumer is a scheduled Claude routine that grows the catalog by demand:

1. `GET /api/admin/topics/standings` → read `poll[0]` (yesterday's most-voted topic).
2. `GET /api/admin/questions?category=<topic>` → gather what already exists.
3. Generate fresh, non-duplicate questions for the topic.
4. `POST /api/admin/questions/bulk` → insert them.
5. `PATCH /api/admin/topics/{id}` → mark the topic `live`. Live topics **stay** in the
   poll: one that keeps winning simply signals demand for *more* questions next time.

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
  routers/           daily · auth · stats · practice · profile · topics · health
  seed/              loader + bundled data (curated + OTDB snapshot)
alembic/             migrations
tests/               pure logic + API/auth/stats (SQLite-backed)
```
