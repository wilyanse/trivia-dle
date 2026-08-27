"""Practice (extra) game orchestration (BE-013).

Same mechanic as the daily (reuses app/game/*), but non-daily sessions with their
OWN stats that never touch the daily streak (DECISIONS: practice = separate stats).
Sessions are addressed by an opaque token so they are non-enumerable.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..game.grading import grade_letters, is_all_correct, word_cells
from ..game.match import fuzzy_match_guess1
from ..game.normalize import build_structure, extract_core
from ..models import (
    Category,
    PracticeGuess,
    PracticePlay,
    PracticeStats,
    Question,
    User,
)
from ..schemas import GuessView, PracticeState

MAX_GUESSES = 5
FREEFORM_GUESS = 1  # guess 1 is free-form; guesses 2..5 are length-locked


def _structure_of(question: Question):
    return build_structure(question.answer_text)


def _unlocked_clue_count(effective_guess_number: int) -> int:
    """Clue i unlocks at guess i+2 (clue1@g3, clue2@g4, clue3@g5)."""
    return max(0, min(3, effective_guess_number - 2))


def _clues(question: Question, count: int) -> list[str]:
    all_clues = [question.clue_1, question.clue_2, question.clue_3]
    return [c for c in all_clues[:count] if c]


def _new_session_token() -> str:
    return secrets.token_urlsafe(16)


def _effective_allow_repeats(user: User, override: bool | None) -> bool:
    return override if override is not None else user.allow_repeats


def select_practice_question(
    db: Session,
    user: User,
    *,
    category: str | None,
    allow_repeats: bool,
) -> Question:
    """Pick an active question for a practice session.

    Filtered by category name when given. When `allow_repeats` is False, questions the
    user has already played in practice are excluded — but if that would leave nothing,
    we fall back to the full (filtered) pool so practice never dead-ends.
    """
    base = select(Question).where(Question.active.is_(True))
    if category:
        base = base.join(Category, Question.category_id == Category.id).where(
            func.lower(Category.name) == category.strip().lower()
        )

    def _pool(exclude_played: bool) -> list[Question]:
        stmt = base
        if exclude_played:
            played_subq = select(PracticePlay.question_id).where(
                PracticePlay.user_id == user.id
            )
            stmt = stmt.where(Question.id.notin_(played_subq))
        return list(db.scalars(stmt.order_by(Question.id)))

    pool = _pool(exclude_played=not allow_repeats)
    if not pool and not allow_repeats:
        pool = _pool(exclude_played=False)  # fall back rather than 500
    if not pool:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "No questions available for that category",
        )
    return secrets.choice(pool)


def start_practice(
    db: Session,
    user: User,
    *,
    category: str | None,
    allow_repeats: bool | None,
) -> PracticeState:
    question = select_practice_question(
        db,
        user,
        category=category,
        allow_repeats=_effective_allow_repeats(user, allow_repeats),
    )
    play = PracticePlay(
        session_token=_new_session_token(),
        user_id=user.id,
        question_id=question.id,
        status="in_progress",
    )
    db.add(play)
    db.commit()
    db.refresh(play)
    return build_practice_state(db, play)


def get_play(db: Session, user: User, session_id: str) -> PracticePlay:
    play = db.scalar(
        select(PracticePlay).where(
            PracticePlay.session_token == session_id,
            PracticePlay.user_id == user.id,  # ownership check (404 if not the caller's)
        )
    )
    if play is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Practice session not found")
    return play


def build_practice_state(db: Session, play: PracticePlay) -> PracticeState:
    question = play.question
    structure = _structure_of(question)

    guess_count = play.guess_count
    game_status = play.status
    terminal = game_status in ("won", "lost")

    effective_guess_number = guess_count if terminal else guess_count + 1

    # Structure is revealed only after guess 1 has been submitted.
    revealed = guess_count >= 1
    word_count = structure.word_count if revealed else None
    lens = list(structure.lens) if revealed else None
    article = structure.article if revealed else None
    templates = list(structure.word_templates) if revealed else None

    guess_views = [
        GuessView(
            guess_number=g.guess_number,
            text=g.guess_text,
            letter_states=g.letter_states,
            word_cells=g.word_cells,
            correct=g.is_correct,
        )
        for g in play.guesses
    ]

    clue_count = _unlocked_clue_count(effective_guess_number)

    return PracticeState(
        session_id=play.session_token,
        question=question.question_text,
        category=question.category.name if question.category else None,
        difficulty=question.difficulty,
        status=game_status,  # type: ignore[arg-type]
        guess_number=min(effective_guess_number, MAX_GUESSES) if not terminal else guess_count,
        guesses_allowed=MAX_GUESSES,
        guesses_remaining=max(0, MAX_GUESSES - guess_count),
        word_count=word_count,
        lens=lens,
        article=article,
        word_templates=templates,
        clues=_clues(question, clue_count),
        guesses=guess_views,
        answer=question.answer_text if terminal else None,
        attribution=question.attribution,
    )


def submit_guess(db: Session, play: PracticePlay, raw_guess: str) -> PracticeState:
    """Evaluate one practice guess server-side and persist it. Returns updated state."""
    if play.status in ("won", "lost"):
        raise HTTPException(status.HTTP_409_CONFLICT, "This practice game is already finished")
    if play.guess_count >= MAX_GUESSES:
        raise HTTPException(status.HTTP_409_CONFLICT, "No guesses remaining")

    _enforce_min_interval(play)

    question = play.question
    structure = _structure_of(question)
    guess_number = play.guess_count + 1
    guess_text = raw_guess.strip()

    letter_states = None
    cells = None
    is_correct = False

    if guess_number == FREEFORM_GUESS:
        is_correct = fuzzy_match_guess1(
            guess_text, structure, question.accepted_answers or []
        )
    else:
        guess_core = extract_core(guess_text)
        if len(guess_core) != structure.core_length:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                f"Guess must have exactly {structure.core_length} letters "
                f"(got {len(guess_core)})",
            )
        letter_states = grade_letters(structure.core, guess_core)
        cells = word_cells(letter_states, structure.lens)
        is_correct = is_all_correct(letter_states)

    db.add(
        PracticeGuess(
            practice_play_id=play.id,
            guess_number=guess_number,
            guess_text=guess_text,
            letter_states=letter_states,
            word_cells=cells,
            is_correct=is_correct,
        )
    )
    play.guess_count = guess_number

    became_terminal = False
    if is_correct:
        play.status = "won"
        play.won_on_guess = guess_number
        play.finished_at = datetime.now(UTC)
        became_terminal = True
    elif play.guess_count >= MAX_GUESSES:
        play.status = "lost"
        play.finished_at = datetime.now(UTC)
        became_terminal = True

    if became_terminal:
        _record_practice_result(
            db, play.user, won=(play.status == "won"), winning_guess=play.won_on_guess
        )

    db.commit()
    db.refresh(play)
    return build_practice_state(db, play)


def _record_practice_result(
    db: Session, user: User, *, won: bool, winning_guess: int | None
) -> PracticeStats:
    """Fold one completed practice game into practice-only stats. Never touches the
    daily `Stats`/streak."""
    stats = db.scalar(select(PracticeStats).where(PracticeStats.user_id == user.id))
    if stats is None:
        stats = PracticeStats(user_id=user.id, guess_distribution={})
        db.add(stats)
        db.flush()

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


def _enforce_min_interval(play: PracticePlay) -> None:
    settings = get_settings()
    if not play.guesses:
        return
    last = max(play.guesses, key=lambda g: g.guess_number)
    if last.created_at is None:
        return
    last_ts = last.created_at
    if last_ts.tzinfo is None:
        last_ts = last_ts.replace(tzinfo=UTC)
    elapsed_ms = (datetime.now(UTC) - last_ts).total_seconds() * 1000
    if elapsed_ms < settings.min_guess_interval_ms:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Guessing too fast — slow down a moment",
        )
