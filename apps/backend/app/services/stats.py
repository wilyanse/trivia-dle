"""Stats & streak service (BE-009).

Updated once, when a game reaches a terminal state. A streak counts consecutive
UTC days *played*; missing a UTC day resets the current streak to that day's game.
"""

from __future__ import annotations

from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models import Stats, User


def get_or_create_stats(db: Session, user: User) -> Stats:
    stats = db.scalar(select(Stats).where(Stats.user_id == user.id))
    if stats is not None:
        return stats

    # Insert inside a savepoint so a concurrent creator racing us on the
    # uq_stats_user unique constraint doesn't poison the outer transaction —
    # the savepoint rolls back cleanly and we adopt the row they committed.
    try:
        with db.begin_nested():
            stats = Stats(user_id=user.id, guess_distribution={})
            db.add(stats)
            db.flush()
        return stats
    except IntegrityError:
        stats = db.scalar(select(Stats).where(Stats.user_id == user.id))
        if stats is None:
            raise
        return stats


def record_game_result(
    db: Session,
    user: User,
    *,
    puzzle_date: date,
    won: bool,
    winning_guess: int | None,
) -> Stats:
    """Fold one completed daily game into the user's aggregate stats.

    Idempotency at the play level is handled by the caller (a play is completed
    once); this function assumes it is invoked exactly once per completed game.
    """
    stats = get_or_create_stats(db, user)

    # Streak logic based on the puzzle's UTC date vs the last played date.
    if stats.last_played_date is None:
        stats.current_streak = 1
    elif puzzle_date == stats.last_played_date:
        # Defensive: shouldn't double-count the same day.
        pass
    elif puzzle_date == stats.last_played_date + timedelta(days=1):
        stats.current_streak += 1
    else:
        stats.current_streak = 1

    stats.last_played_date = puzzle_date
    stats.max_streak = max(stats.max_streak, stats.current_streak)

    stats.played += 1
    if won:
        stats.wins += 1
        if winning_guess is not None:
            dist = dict(stats.guess_distribution or {})
            key = str(winning_guess)
            dist[key] = dist.get(key, 0) + 1
            stats.guess_distribution = dist

    db.flush()
    return stats


def recompute_stats(db: Session, user: User) -> Stats:
    """Rebuild a user's aggregate stats from their completed plays, in UTC-date order.

    Used after a guest->account merge, where plays arrive out of band.
    """
    from ..models import DailyPuzzle, Play  # local import to avoid a cycle at module load

    stats = get_or_create_stats(db, user)
    stats.played = 0
    stats.wins = 0
    stats.current_streak = 0
    stats.max_streak = 0
    stats.last_played_date = None
    stats.guess_distribution = {}

    rows = db.execute(
        select(Play, DailyPuzzle.puzzle_date)
        .join(DailyPuzzle, Play.daily_puzzle_id == DailyPuzzle.id)
        .where(Play.user_id == user.id, Play.status.in_(("won", "lost")))
        .order_by(DailyPuzzle.puzzle_date)
    ).all()

    for play, puzzle_date in rows:
        record_game_result(
            db,
            user,
            puzzle_date=puzzle_date,
            won=(play.status == "won"),
            winning_guess=play.won_on_guess,
        )
    return stats


def win_pct(stats: Stats) -> float:
    if stats.played == 0:
        return 0.0
    return round(100.0 * stats.wins / stats.played, 1)
