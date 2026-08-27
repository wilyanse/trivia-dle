"""Practice / extra game endpoints (BE-013).

  POST /api/practice                      -> start a new practice game (201)
  POST /api/practice/{session_id}/guess   -> evaluate one guess, return updated state
  GET  /api/practice/{session_id}         -> resume a practice game

Same mechanic as the daily; separate stats that never touch the daily streak. Identity
is required (a guest token is fine), mirroring /api/daily/guess.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from ..deps import CurrentUser, DbSession, guess_limiter
from ..schemas import GuessRequest, PracticeStartRequest, PracticeState
from ..services import practice as practice_service

router = APIRouter(prefix="/practice", tags=["practice"])


@router.post("", response_model=PracticeState, status_code=status.HTTP_201_CREATED)
def start_practice(
    body: PracticeStartRequest, db: DbSession, user: CurrentUser
) -> PracticeState:
    """Start a new practice game. Optionally filtered by category; `allow_repeats`
    overrides the caller's stored preference for this session."""
    return practice_service.start_practice(
        db, user, category=body.category, allow_repeats=body.allow_repeats
    )


@router.post("/{session_id}/guess", response_model=PracticeState)
def post_guess(
    session_id: str, body: GuessRequest, db: DbSession, user: CurrentUser
) -> PracticeState:
    """Submit a guess for a practice session the caller owns. Rate-limited like daily."""
    if not guess_limiter.allow(f"user:{user.id}"):
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Too many guesses — please slow down"
        )
    play = practice_service.get_play(db, user, session_id)
    return practice_service.submit_guess(db, play, body.guess)


@router.get("/{session_id}", response_model=PracticeState)
def get_practice(session_id: str, db: DbSession, user: CurrentUser) -> PracticeState:
    """Resume a practice game (only the caller's own session; 404 otherwise)."""
    play = practice_service.get_play(db, user, session_id)
    return practice_service.build_practice_state(db, play)
