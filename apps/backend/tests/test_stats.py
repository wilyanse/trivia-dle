"""Stats & streak service (BE-009)."""

from __future__ import annotations

from datetime import date

from sqlalchemy import select

from app.db import SessionLocal
from app.models import Stats, User
from app.services import stats as stats_service


def _make_user(db) -> User:
    user = User(is_guest=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_streak_increments_on_consecutive_days(db):
    user = _make_user(db)
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 1), won=True, winning_guess=2)
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 2), won=True, winning_guess=3)
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 3), won=False, winning_guess=None)
    db.commit()

    stats = stats_service.get_or_create_stats(db, user)
    assert stats.played == 3
    assert stats.wins == 2
    assert stats.current_streak == 3  # played all three consecutive UTC days
    assert stats.max_streak == 3
    assert stats.guess_distribution == {"2": 1, "3": 1}
    assert stats_service.win_pct(stats) == round(100 * 2 / 3, 1)


def test_streak_resets_after_missed_day(db):
    user = _make_user(db)
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 1), won=True, winning_guess=1)
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 2), won=True, winning_guess=1)
    # Skip Jan 3 -> next played day is Jan 4, streak resets to 1.
    stats_service.record_game_result(db, user, puzzle_date=date(2026, 1, 4), won=True, winning_guess=1)
    db.commit()

    stats = stats_service.get_or_create_stats(db, user)
    assert stats.current_streak == 1
    assert stats.max_streak == 2
    assert stats.played == 3
    assert stats.guess_distribution == {"1": 3}


def test_get_or_create_recovers_from_concurrent_insert(db, monkeypatch):
    """A racing creator hitting uq_stats_user must not surface a 500.

    Reproduces the production race where two requests for the same user both
    see no stats row and both INSERT: the loser adopts the committed row via
    the savepoint recovery instead of poisoning the transaction.
    """
    user = _make_user(db)

    # Another request already created & committed this user's stats row.
    with SessionLocal() as other:
        other.add(Stats(user_id=user.id, guess_distribution={}))
        other.commit()
        existing_id = other.scalar(select(Stats.id).where(Stats.user_id == user.id))

    # Force our session down the create path, as if our existence check had run
    # before the other transaction committed: return None only on that first call.
    real_scalar = db.scalar
    calls = {"n": 0}

    def flaky_scalar(stmt, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            return None
        return real_scalar(stmt, *args, **kwargs)

    monkeypatch.setattr(db, "scalar", flaky_scalar)

    stats = stats_service.get_or_create_stats(db, user)
    assert stats.user_id == user.id
    assert stats.id == existing_id  # adopted the concurrently-created row, no error


def test_recompute_matches_incremental(db):
    """recompute_stats (used by merge) rebuilds identical aggregates from plays."""
    from app.game.selector import utc_today
    from app.models import DailyPuzzle, Play, Question

    user = _make_user(db)
    questions = db.query(Question).limit(3).all()
    assert len(questions) >= 3

    base = utc_today()
    from datetime import timedelta

    for i, q in enumerate(questions):
        daily = DailyPuzzle(puzzle_date=base - timedelta(days=2 - i), question_id=q.id)
        db.add(daily)
        db.flush()
        db.add(
            Play(
                user_id=user.id,
                daily_puzzle_id=daily.id,
                status="won" if i != 1 else "lost",
                guess_count=2,
                won_on_guess=2 if i != 1 else None,
            )
        )
    db.commit()

    stats = stats_service.recompute_stats(db, user)
    db.commit()
    assert stats.played == 3
    assert stats.wins == 2
    assert stats.current_streak == 3
    assert stats.guess_distribution == {"2": 2}
