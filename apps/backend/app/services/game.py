"""Game session orchestration (BE-006 / BE-007).

Owns: starting/resuming a user's daily game, evaluating a guess server-side, the
reveal rules (never leak the answer early), clue unlocks, the 5-guess cap, and the
hand-off to the stats service on completion.
"""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..game.grading import grade_letters, is_all_correct, word_cells
from ..game.match import fuzzy_match_guess1
from ..game.normalize import build_structure, extract_core
from ..game.selector import next_utc_midnight
from ..models import DailyPuzzle, Guess, Play, Question, User
from ..schemas import DailyState, GuessView
from . import stats as stats_service

MAX_GUESSES = 5
FREEFORM_GUESS = 1  # guess 1 is free-form; guesses 2..5 are length-locked


def _structure_of(question: Question):
    return build_structure(question.answer_text)


def get_or_create_play(db: Session, user: User, daily: DailyPuzzle) -> Play:
    play = db.scalar(
        select(Play).where(Play.user_id == user.id, Play.daily_puzzle_id == daily.id)
    )
    if play is None:
        play = Play(user_id=user.id, daily_puzzle_id=daily.id, status="in_progress")
        db.add(play)
        db.flush()
    return play


def _unlocked_clue_count(effective_guess_number: int) -> int:
    """Clue i unlocks at guess i+2 (clue1@g3, clue2@g4, clue3@g5)."""
    return max(0, min(3, effective_guess_number - 2))


def _clues(question: Question, count: int) -> list[str]:
    all_clues = [question.clue_1, question.clue_2, question.clue_3]
    return [c for c in all_clues[:count] if c]


def build_daily_state(
    db: Session,
    daily: DailyPuzzle,
    play: Play | None,
) -> DailyState:
    question = daily.question
    structure = _structure_of(question)

    guess_count = play.guess_count if play else 0
    game_status = play.status if play else "in_progress"
    terminal = game_status in ("won", "lost")

    # Guess the player is on / ended on.
    effective_guess_number = guess_count if terminal else guess_count + 1

    # Structure is revealed only after guess 1 has been submitted.
    revealed = guess_count >= 1
    word_count = structure.word_count if revealed else None
    lens = list(structure.lens) if revealed else None
    article = structure.article if revealed else None
    templates = list(structure.word_templates) if revealed else None

    guess_views: list[GuessView] = []
    if play:
        for g in play.guesses:
            guess_views.append(
                GuessView(
                    guess_number=g.guess_number,
                    text=g.guess_text,
                    letter_states=g.letter_states,
                    word_cells=g.word_cells,
                    correct=g.is_correct,
                )
            )

    clue_count = _unlocked_clue_count(effective_guess_number)

    return DailyState(
        date=daily.puzzle_date,
        puzzle_id=daily.id,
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
        next_puzzle_utc=next_utc_midnight(),
        attribution=question.attribution,
    )


def submit_guess(db: Session, user: User, daily: DailyPuzzle, raw_guess: str) -> DailyState:
    """Evaluate one guess server-side and persist it. Returns the updated full state."""
    play = get_or_create_play(db, user, daily)

    if play.status in ("won", "lost"):
        raise HTTPException(status.HTTP_409_CONFLICT, "Today's game is already finished")

    if play.guess_count >= MAX_GUESSES:
        raise HTTPException(status.HTTP_409_CONFLICT, "No guesses remaining")

    # Per-play minimum interval between guesses (anti-cheat / anti-spam).
    _enforce_min_interval(play)

    question = daily.question
    structure = _structure_of(question)
    guess_number = play.guess_count + 1
    guess_text = raw_guess.strip()

    letter_states = None
    cells = None
    is_correct = False

    if guess_number == FREEFORM_GUESS:
        # Free-form guess 1: fuzzy/synonym tolerance, no per-letter feedback.
        is_correct = fuzzy_match_guess1(
            guess_text, structure, question.accepted_answers or []
        )
    else:
        # Guesses 2-5 are length-locked to the answer's core letters.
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

    guess_row = Guess(
        play_id=play.id,
        guess_number=guess_number,
        guess_text=guess_text,
        letter_states=letter_states,
        word_cells=cells,
        is_correct=is_correct,
    )
    db.add(guess_row)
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
        stats_service.record_game_result(
            db,
            user,
            puzzle_date=daily.puzzle_date,
            won=(play.status == "won"),
            winning_guess=play.won_on_guess,
        )

    db.commit()
    db.refresh(play)
    return build_daily_state(db, daily, play)


def _enforce_min_interval(play: Play) -> None:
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
