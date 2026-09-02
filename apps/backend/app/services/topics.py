"""Topic request + voting service (BE-016).

Rules (DECISIONS 2026-08-21):
  * a free-form request is fuzzy-matched to an existing poll option — a match counts
    as a vote; an unmatched request becomes a NEW poll choice (with the caller's vote);
  * the poll holds at most 5 GLOBAL choices at a time;
  * 1 vote per user per option;
  * voting requires a real account — guests are rejected (anti-brigade).
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..game.match import levenshtein
from ..game.normalize import normalize_loose
from ..models import Category, Question, TopicOption, TopicVote, User
from ..schemas import TopicOptionView, TopicPollView, TopicStandingItem, TopicStandingsView

MAX_POLL_CHOICES = 5


def require_account(user: User) -> None:
    """Voting is account-only. A guest identity gets a clear 403 (anon gets 401 upstream
    via the required-auth dependency)."""
    if user.is_guest:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "Create an account to request topics or vote",
        )


def _vote_counts(db: Session) -> dict[int, int]:
    rows = db.execute(
        select(TopicVote.topic_option_id, func.count(TopicVote.id)).group_by(
            TopicVote.topic_option_id
        )
    ).all()
    return {option_id: count for option_id, count in rows}


def build_poll(db: Session, user: User | None) -> TopicPollView:
    options = list(db.scalars(select(TopicOption).order_by(TopicOption.created_at, TopicOption.id)))
    counts = _vote_counts(db)

    voted_ids: set[int] = set()
    if user is not None and not user.is_guest:
        voted_ids = {
            oid
            for (oid,) in db.execute(
                select(TopicVote.topic_option_id).where(TopicVote.user_id == user.id)
            ).all()
        }

    poll = [
        TopicOptionView(
            id=o.id,
            name=o.name,
            votes=counts.get(o.id, 0),
            status=o.status,  # type: ignore[arg-type]
            voted=o.id in voted_ids,
        )
        for o in options
    ]
    # Most-voted first, then oldest — a stable, useful ordering for the FE.
    poll.sort(key=lambda p: (-p.votes, p.id))
    return TopicPollView(poll=poll, total_votes=sum(counts.values()))


def _find_match(db: Session, norm: str) -> TopicOption | None:
    """Fuzzy-match a normalized request to an existing option (exact-normalized first,
    then a small edit distance / containment tolerance)."""
    if not norm:
        return None
    exact = db.scalar(select(TopicOption).where(TopicOption.norm_name == norm))
    if exact is not None:
        return exact
    for option in db.scalars(select(TopicOption)):
        target = option.norm_name
        if not target:
            continue
        # Containment (e.g. "space" ⊂ "space exploration") or ~1 typo per 6 chars.
        if norm in target or target in norm:
            return option
        threshold = max(1, min(len(norm), len(target)) // 6)
        if levenshtein(norm, target) <= threshold:
            return option
    return None


def _cast_vote(db: Session, option: TopicOption, user: User) -> None:
    """Idempotently register one vote (1 per user per option)."""
    existing = db.scalar(
        select(TopicVote).where(
            TopicVote.topic_option_id == option.id, TopicVote.user_id == user.id
        )
    )
    if existing is None:
        db.add(TopicVote(topic_option_id=option.id, user_id=user.id))
        db.flush()


def request_topic(db: Session, user: User, text: str) -> TopicPollView:
    require_account(user)
    name = text.strip()
    norm = normalize_loose(name)
    if not norm:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Topic text is empty")

    match = _find_match(db, norm)
    if match is not None:
        _cast_vote(db, match, user)
        db.commit()
        return build_poll(db, user)

    # No match → a new choice, if the global poll has room.
    count = db.scalar(select(func.count(TopicOption.id))) or 0
    if count >= MAX_POLL_CHOICES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            f"The topic poll is full ({MAX_POLL_CHOICES} choices). Vote for an existing one.",
        )

    option = TopicOption(name=name, norm_name=norm, status="queued", created_by=user.id)
    db.add(option)
    db.flush()
    _cast_vote(db, option, user)
    db.commit()
    return build_poll(db, user)


def toggle_vote(db: Session, user: User, option_id: int, *, add: bool) -> TopicPollView:
    require_account(user)
    option = db.get(TopicOption, option_id)
    if option is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic option not found")

    existing = db.scalar(
        select(TopicVote).where(
            TopicVote.topic_option_id == option.id, TopicVote.user_id == user.id
        )
    )
    if add and existing is None:
        db.add(TopicVote(topic_option_id=option.id, user_id=user.id))
    elif not add and existing is not None:
        db.delete(existing)
    db.commit()
    return build_poll(db, user)


# ------------------------------------------------------------------- admin (BE-018)
def _utc_day_bounds(day: date) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=UTC)
    return start, start + timedelta(days=1)


def _votes_in_window(db: Session, start: datetime, end: datetime) -> dict[int, int]:
    """Votes CAST within [start, end) per option — the daily demand signal the content
    routine picks its winner from (not cumulative all-time votes)."""
    rows = db.execute(
        select(TopicVote.topic_option_id, func.count(TopicVote.id))
        .where(TopicVote.created_at >= start, TopicVote.created_at < end)
        .group_by(TopicVote.topic_option_id)
    ).all()
    return {option_id: count for option_id, count in rows}


def _active_question_counts_by_name(db: Session) -> dict[str, int]:
    """Active-question count per category, keyed by lowercased category name — so a
    topic can be joined to 'how many questions already exist for it'."""
    rows = db.execute(
        select(func.lower(Category.name), func.count(Question.id))
        .outerjoin(
            Question, (Question.category_id == Category.id) & (Question.active.is_(True))
        )
        .group_by(Category.id, Category.name)
    ).all()
    return {name: count for name, count in rows}


def daily_standings(db: Session, day: date) -> TopicStandingsView:
    """Poll standings ranked by votes cast during ``day`` (UTC). The top entry is the
    winning topic for that day — what the content routine should generate for."""
    start, end = _utc_day_bounds(day)
    window = _votes_in_window(db, start, end)
    totals = _vote_counts(db)
    q_counts = _active_question_counts_by_name(db)

    items = [
        TopicStandingItem(
            id=o.id,
            name=o.name,
            status=o.status,  # type: ignore[arg-type]
            votes=window.get(o.id, 0),
            total_votes=totals.get(o.id, 0),
            question_count=q_counts.get(o.name.lower(), 0),
        )
        for o in db.scalars(select(TopicOption))
    ]
    # Highest daily votes first; ties broken by all-time votes, then oldest option.
    items.sort(key=lambda i: (-i.votes, -i.total_votes, i.id))
    return TopicStandingsView(date=day, poll=items)


def set_topic_status(db: Session, option_id: int, new_status: str) -> TopicOption:
    option = db.get(TopicOption, option_id)
    if option is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Topic option not found")
    option.status = new_status
    db.commit()
    db.refresh(option)
    return option
