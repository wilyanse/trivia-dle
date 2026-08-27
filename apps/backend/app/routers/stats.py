"""Stats endpoint (BE-009)."""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import CurrentUser, DbSession
from ..schemas import StatsView
from ..services import stats as stats_service

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsView)
def get_stats(db: DbSession, user: CurrentUser) -> StatsView:
    stats = stats_service.get_or_create_stats(db, user)
    db.commit()
    return StatsView(
        played=stats.played,
        wins=stats.wins,
        win_pct=stats_service.win_pct(stats),
        current_streak=stats.current_streak,
        max_streak=stats.max_streak,
        guess_distribution=dict(stats.guess_distribution or {}),
        last_played_date=stats.last_played_date,
    )
