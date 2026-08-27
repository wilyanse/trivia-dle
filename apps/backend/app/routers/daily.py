"""Daily game endpoints (BE-006 / BE-007 / BE-010).

  GET  /api/daily        -> today's state for the caller (never the answer)
  POST /api/daily/guess  -> evaluate one guess, return updated state
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from ..deps import CurrentUser, DbSession, OptionalUser, guess_limiter
from ..game.selector import get_or_create_daily
from ..schemas import DailyState, GuessRequest
from ..services import game as game_service

router = APIRouter(prefix="/daily", tags=["daily"])


@router.get("", response_model=DailyState)
def get_daily(db: DbSession, user: OptionalUser) -> DailyState:
    """Today's puzzle. Anonymous callers get a fresh, un-started view; authenticated
    callers (guest or account) get their in-progress/finished game."""
    daily = get_or_create_daily(db)
    play = None
    if user is not None:
        play = game_service.get_or_create_play(db, user, daily)
        db.commit()
    return game_service.build_daily_state(db, daily, play)


@router.post("/guess", response_model=DailyState)
def post_guess(body: GuessRequest, db: DbSession, user: CurrentUser) -> DailyState:
    """Submit a guess. Requires identity (guest token is fine). Rate-limited."""
    if not guess_limiter.allow(f"user:{user.id}"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many guesses — please slow down"
        )
    daily = get_or_create_daily(db)
    return game_service.submit_guess(db, user, daily, body.guess)
