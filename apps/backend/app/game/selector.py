"""Daily puzzle selection (BE-004).

Deterministic per UTC date, exactly one row per date in `daily_puzzles`, and a
question is never reused (enforced by the unique constraint on question_id).
"""

from __future__ import annotations

import hashlib
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import DailyPuzzle, Question


def utc_today() -> date:
    return datetime.now(UTC).date()


def next_utc_midnight(reference: datetime | None = None) -> datetime:
    now = reference or datetime.now(UTC)
    tomorrow = (now + timedelta(days=1)).date()
    return datetime(tomorrow.year, tomorrow.month, tomorrow.day, tzinfo=UTC)


def _deterministic_index(puzzle_date: date, pool_size: int) -> int:
    """Stable index in [0, pool_size) derived from the date — same date, same pick."""
    digest = hashlib.sha256(puzzle_date.isoformat().encode()).hexdigest()
    return int(digest, 16) % pool_size


def get_or_create_daily(db: Session, puzzle_date: date | None = None) -> DailyPuzzle:
    """Return today's puzzle, creating it deterministically on first access.

    Selection is over the pool of active questions not yet used for any date, so the
    daily never repeats. Concurrent creation is resolved via the unique date constraint.
    """
    puzzle_date = puzzle_date or utc_today()

    existing = db.scalar(
        select(DailyPuzzle).where(DailyPuzzle.puzzle_date == puzzle_date)
    )
    if existing is not None:
        return existing

    used_subq = select(DailyPuzzle.question_id)
    pool = list(
        db.scalars(
            select(Question)
            .where(Question.active.is_(True))
            .where(Question.id.notin_(used_subq))
            .order_by(Question.id)
        )
    )
    if not pool:
        raise RuntimeError(
            "No unused active questions available to select a daily puzzle. Seed more content."
        )

    chosen = pool[_deterministic_index(puzzle_date, len(pool))]
    daily = DailyPuzzle(puzzle_date=puzzle_date, question_id=chosen.id)
    db.add(daily)
    try:
        db.commit()
    except IntegrityError:
        # Another request created it (same date) concurrently — use theirs.
        db.rollback()
        existing = db.scalar(
            select(DailyPuzzle).where(DailyPuzzle.puzzle_date == puzzle_date)
        )
        if existing is None:
            raise
        return existing

    db.refresh(daily)
    return daily
