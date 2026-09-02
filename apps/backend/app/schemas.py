"""Pydantic request/response contracts (these drive the published OpenAPI spec)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

LetterState = Literal["correct", "present", "absent"]
WordCell = Literal["g", "y", "x"]
GameStatus = Literal["in_progress", "won", "lost"]


# --------------------------------------------------------------------------- daily
class GuessView(BaseModel):
    guess_number: int = Field(..., ge=1, le=5)
    text: str
    # Null for guess 1 (free-form, no letter feedback).
    letter_states: list[LetterState] | None = None
    word_cells: list[WordCell] | None = None
    correct: bool


class DailyState(BaseModel):
    """Full state of today's game for the caller. The answer's letters are NEVER
    present here until the game is over (won or lost)."""

    date: date
    puzzle_id: int
    question: str
    category: str | None = None
    difficulty: str | None = None
    status: GameStatus
    guess_number: int = Field(..., description="Next guess to play (1..5), clamped at 5 when done")
    guesses_allowed: int = 5
    guesses_remaining: int

    # Grid structure — revealed only AFTER guess 1 (null before).
    word_count: int | None = None
    lens: list[int] | None = None
    article: str | None = None
    word_templates: list[str] | None = None

    clues: list[str] = Field(default_factory=list, description="Clues unlocked so far")
    guesses: list[GuessView] = Field(default_factory=list)

    # Populated only on terminal status.
    answer: str | None = None

    next_puzzle_utc: datetime
    attribution: str | None = None


class GuessRequest(BaseModel):
    guess: str = Field(..., min_length=1, max_length=255)


# ----------------------------------------------------------------------- practice
class PracticeStartRequest(BaseModel):
    category: str | None = Field(default=None, max_length=120)
    # Overrides the caller's stored `allow_repeats` preference when provided.
    allow_repeats: bool | None = None


class PracticeState(BaseModel):
    """Full state of one practice game. Same shape as DailyState (so the FE reuses its
    board rendering) minus the daily-only fields, plus an opaque `session_id`. The
    answer's letters are NEVER present here until the game is over (won or lost)."""

    session_id: str
    question: str
    category: str | None = None
    difficulty: str | None = None
    status: GameStatus
    guess_number: int = Field(..., description="Next guess to play (1..5), clamped at 5 when done")
    guesses_allowed: int = 5
    guesses_remaining: int

    # Grid structure — revealed only AFTER guess 1 (null before).
    word_count: int | None = None
    lens: list[int] | None = None
    article: str | None = None
    word_templates: list[str] | None = None

    clues: list[str] = Field(default_factory=list, description="Clues unlocked so far")
    guesses: list[GuessView] = Field(default_factory=list)

    # Populated only on terminal status.
    answer: str | None = None

    attribution: str | None = None


# --------------------------------------------------------------------------- auth
class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str | None = Field(default=None, max_length=80)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class MergeRequest(BaseModel):
    guest_token: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"
    user: UserView


class GuestTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserView


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str | None = None
    display_name: str | None = None
    is_guest: bool


# --------------------------------------------------------------------------- stats
class StatsView(BaseModel):
    played: int
    wins: int
    win_pct: float
    current_streak: int
    max_streak: int
    guess_distribution: dict[str, int]
    last_played_date: date | None = None


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str
    version: str


# ---------------------------------------------------------------- profile (BE-015)
class MeView(BaseModel):
    id: int
    email: str | None = None
    display_name: str | None = None
    is_guest: bool
    allow_repeats: bool
    categories: list[str] = Field(
        default_factory=list, description="Opted-in category names (empty = all categories)"
    )


class MeUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    allow_repeats: bool | None = None
    # Full replacement of the opt-in set when provided (category names).
    categories: list[str] | None = None


class CategoryView(BaseModel):
    name: str
    count: int


# ----------------------------------------------------------------- topics (BE-016)
TopicStatus = Literal["queued", "generating", "live"]


class TopicRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=120)


class TopicOptionView(BaseModel):
    id: int
    name: str
    votes: int
    status: TopicStatus
    voted: bool = False


class TopicPollView(BaseModel):
    poll: list[TopicOptionView] = Field(default_factory=list)
    total_votes: int


class TopicStandingItem(BaseModel):
    """One topic in the admin standings for a given day."""

    id: int
    name: str
    status: TopicStatus
    votes: int = Field(..., description="Votes CAST during the day (the demand signal).")
    total_votes: int = Field(..., description="All-time votes, for context.")
    question_count: int = Field(
        ..., description="Active questions already in the matching category."
    )


class TopicStandingsView(BaseModel):
    """Poll standings for one UTC day, ranked by that day's votes. `poll[0]` is the
    winning topic the content routine should generate for."""

    date: date
    poll: list[TopicStandingItem] = Field(default_factory=list)


class TopicUpdate(BaseModel):
    status: TopicStatus


# ------------------------------------------------------------------ admin (BE-018)
Difficulty = Literal["easy", "medium", "hard"]


class QuestionCreate(BaseModel):
    """Admin payload for a direct question insert. Grid structure (letter/word
    counts) is derived server-side from `answer`, never sent by the caller. Any clue
    left unset is filled from the deterministic auto-clue ladder."""

    category: str = Field(..., min_length=1, max_length=120)
    question: str = Field(..., min_length=1)
    answer: str = Field(..., min_length=1, max_length=255)
    difficulty: Difficulty | None = None
    accepted_answers: list[str] = Field(default_factory=list)
    clue_1: str | None = None
    clue_2: str | None = None
    clue_3: str | None = None
    external_id: str | None = Field(
        default=None,
        max_length=120,
        description="Optional stable id; auto-derived from question+answer if omitted.",
    )
    attribution: str | None = Field(default=None, max_length=255)
    license: str | None = Field(default=None, max_length=120)
    active: bool = True
    allow_similar: bool = Field(
        default=False,
        description="Skip the near-duplicate guard (same-category text-similarity check).",
    )


class QuestionUpdate(BaseModel):
    """Partial update — only the fields present are changed. Editing `answer`
    recomputes the grid structure server-side."""

    category: str | None = Field(default=None, min_length=1, max_length=120)
    question: str | None = Field(default=None, min_length=1)
    answer: str | None = Field(default=None, min_length=1, max_length=255)
    difficulty: Difficulty | None = None
    accepted_answers: list[str] | None = None
    clue_1: str | None = None
    clue_2: str | None = None
    clue_3: str | None = None
    active: bool | None = None


class QuestionView(BaseModel):
    """The stored row, including the server-derived grid structure (safe to return to
    the admin author — this is not the player-facing game state)."""

    id: int
    source: str
    external_id: str | None = None
    category: str | None = None
    difficulty: str | None = None
    question: str
    answer: str
    accepted_answers: list[str] = Field(default_factory=list)
    clue_1: str | None = None
    clue_2: str | None = None
    clue_3: str | None = None
    word_count: int
    lens: list[int] = Field(default_factory=list)
    active: bool

    @classmethod
    def from_question(cls, q) -> QuestionView:
        return cls(
            id=q.id,
            source=q.source,
            external_id=q.external_id,
            category=q.category.name if q.category else None,
            difficulty=q.difficulty,
            question=q.question_text,
            answer=q.answer_text,
            accepted_answers=list(q.accepted_answers or []),
            clue_1=q.clue_1,
            clue_2=q.clue_2,
            clue_3=q.clue_3,
            word_count=len(q.answer_lens or []),
            lens=list(q.answer_lens or []),
            active=q.active,
        )


class BulkQuestionCreate(BaseModel):
    questions: list[QuestionCreate] = Field(..., min_length=1, max_length=200)


class BulkQuestionResult(BaseModel):
    created: list[QuestionView] = Field(default_factory=list)
    errors: list[str] = Field(
        default_factory=list,
        description="Per-item '<index>: <reason>' for questions that were skipped.",
    )


TokenResponse.model_rebuild()
GuestTokenResponse.model_rebuild()
