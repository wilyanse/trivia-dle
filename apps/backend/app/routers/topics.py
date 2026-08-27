"""Topic request + voting endpoints (BE-016).

  GET    /api/topics             -> the global poll (public; voted=false when anon)
  POST   /api/topics             -> request a topic: fuzzy-match=vote, else new choice
  POST   /api/topics/{id}/vote   -> add the caller's vote
  DELETE /api/topics/{id}/vote   -> remove the caller's vote

Voting requires a real account (guests get 403); reads are public.
"""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import CurrentUser, DbSession, OptionalUser
from ..schemas import TopicPollView, TopicRequest
from ..services import topics as topics_service

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("", response_model=TopicPollView)
def get_topics(db: DbSession, user: OptionalUser) -> TopicPollView:
    """The current poll. `voted` reflects the caller when signed in to an account."""
    return topics_service.build_poll(db, user)


@router.post("", response_model=TopicPollView)
def request_topic(body: TopicRequest, db: DbSession, user: CurrentUser) -> TopicPollView:
    """Free-form request → fuzzy-match to an existing option (a vote) or a new choice
    (if the poll has room). 403 for guests, 409 when the poll is full and nothing matches."""
    return topics_service.request_topic(db, user, body.text)


@router.post("/{option_id}/vote", response_model=TopicPollView)
def add_vote(option_id: int, db: DbSession, user: CurrentUser) -> TopicPollView:
    return topics_service.toggle_vote(db, user, option_id, add=True)


@router.delete("/{option_id}/vote", response_model=TopicPollView)
def remove_vote(option_id: int, db: DbSession, user: CurrentUser) -> TopicPollView:
    return topics_service.toggle_vote(db, user, option_id, add=False)
