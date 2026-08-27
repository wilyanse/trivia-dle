"""Test configuration.

Pure game-logic tests (normalize/grading/match) need no database. The API tests
run against a throwaway SQLite database so `pytest` works with no daemon; the same
code paths run on Postgres via docker-compose. Environment is set BEFORE importing
the app so settings/engine bind to the test DB.
"""

from __future__ import annotations

import os
import tempfile

# --- configure the environment before importing the app ---------------------
_TMPDIR = tempfile.mkdtemp(prefix="triviadle-test-")
os.environ.setdefault("DATABASE_URL", f"sqlite+pysqlite:///{_TMPDIR}/test.db")
os.environ["JWT_SECRET"] = "test-secret"
os.environ["MIN_GUESS_INTERVAL_MS"] = "0"
os.environ["MAX_GUESSES_PER_MINUTE"] = "1000"
os.environ["SEED_ON_STARTUP"] = "false"
os.environ["OTDB_FETCH"] = "false"
os.environ["LOG_JSON"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete, select  # noqa: E402

from app import models  # noqa: E402,F401  (register tables)
from app.db import Base, SessionLocal, engine  # noqa: E402
from app.deps import guess_limiter  # noqa: E402
from app.game.selector import utc_today  # noqa: E402
from app.main import app  # noqa: E402
from app.seed.loader import seed_all  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def _schema_and_content():
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed_all(db)
    yield
    Base.metadata.drop_all(engine)


@pytest.fixture(autouse=True)
def _clean_gameplay():
    """Reset per-user gameplay between tests; keep the seeded question catalog."""
    guess_limiter.reset()
    with SessionLocal() as db:
        for model in (
            models.TopicVote,
            models.TopicOption,
            models.PracticeGuess,
            models.PracticePlay,
            models.PracticeStats,
            models.UserCategory,
            models.Guess,
            models.Play,
            models.Stats,
            models.DailyPuzzle,
            models.User,
        ):
            db.execute(delete(model))
        db.commit()
    yield


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def guest(client):
    resp = client.post("/api/auth/guest")
    assert resp.status_code == 201
    body = resp.json()
    return {"token": body["access_token"], "user": body["user"]}


@pytest.fixture
def auth_headers(guest):
    return {"Authorization": f"Bearer {guest['token']}"}


@pytest.fixture
def reef_answer(db):
    """Force today's puzzle to the curated 'Great Barrier Reef' question so length
    and grid assertions are deterministic (core GREATBARRIERREEF, lens [5,7,4])."""
    q = db.scalar(
        select(models.Question).where(
            models.Question.external_id == "curated-great-barrier-reef"
        )
    )
    assert q is not None
    db.add(models.DailyPuzzle(puzzle_date=utc_today(), question_id=q.id))
    db.commit()
    return q.answer_text
