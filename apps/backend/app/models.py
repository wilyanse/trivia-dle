"""SQLAlchemy models — the Phase-0 schema.

Portability guardrails (Neon / plain Postgres, also SQLite for tests):
  * generic column types only — no Postgres-specific extensions or types;
  * defaults are applied in Python, not via DB server-side functions;
  * JSON columns use the generic SQLAlchemy JSON type.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    questions: Mapped[list[Question]] = relationship(back_populates="category")


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uq_question_source_external"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False)  # "otdb" | "curated"
    external_id: Mapped[str | None] = mapped_column(String(120), nullable=True)

    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    difficulty: Mapped[str | None] = mapped_column(String(20), nullable=True)

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer_text: Mapped[str] = mapped_column(String(255), nullable=False)

    # Derived grid structure (also recomputable from answer_text; stored for speed/audit).
    answer_core: Mapped[str] = mapped_column(String(255), nullable=False)
    answer_lens: Mapped[list] = mapped_column(JSON, nullable=False)
    answer_article: Mapped[str | None] = mapped_column(String(20), nullable=True)
    word_templates: Mapped[list] = mapped_column(JSON, nullable=False)

    # Curated synonyms/aliases accepted on the free-form guess 1.
    accepted_answers: Mapped[list] = mapped_column(JSON, nullable=False, default=list)

    clue_1: Mapped[str | None] = mapped_column(Text, nullable=True)
    clue_2: Mapped[str | None] = mapped_column(Text, nullable=True)
    clue_3: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Attribution / licensing — OTDB content is CC BY-SA 4.0 and must keep credit.
    attribution: Mapped[str | None] = mapped_column(String(255), nullable=True)
    license: Mapped[str | None] = mapped_column(String(120), nullable=True)

    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    category: Mapped[Category | None] = relationship(back_populates="questions")


class DailyPuzzle(Base):
    __tablename__ = "daily_puzzles"
    __table_args__ = (
        UniqueConstraint("puzzle_date", name="uq_daily_date"),
        UniqueConstraint("question_id", name="uq_daily_question"),  # never reuse a question
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    puzzle_date: Mapped[date] = mapped_column(Date, nullable=False)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    question: Mapped[Question] = relationship()


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True, unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_guest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # Preferences (BE-015). `allow_repeats` is the default used by practice when the
    # request does not override it; opted-in categories live in `user_categories`.
    allow_repeats: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    plays: Mapped[list[Play]] = relationship(back_populates="user")
    stats: Mapped[Stats] = relationship(back_populates="user", uselist=False)
    category_prefs: Mapped[list[UserCategory]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    practice_plays: Mapped[list[PracticePlay]] = relationship(back_populates="user")
    practice_stats: Mapped[PracticeStats] = relationship(
        back_populates="user", uselist=False
    )


class Play(Base):
    """One user's game for one daily puzzle. Idempotent per (user, puzzle)."""

    __tablename__ = "plays"
    __table_args__ = (
        UniqueConstraint("user_id", "daily_puzzle_id", name="uq_play_user_puzzle"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    daily_puzzle_id: Mapped[int] = mapped_column(ForeignKey("daily_puzzles.id"), nullable=False)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    guess_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    won_on_guess: Mapped[int | None] = mapped_column(Integer, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="plays")
    daily_puzzle: Mapped[DailyPuzzle] = relationship()
    guesses: Mapped[list[Guess]] = relationship(
        back_populates="play", order_by="Guess.guess_number"
    )


class Guess(Base):
    __tablename__ = "guesses"
    __table_args__ = (
        UniqueConstraint("play_id", "guess_number", name="uq_guess_play_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    play_id: Mapped[int] = mapped_column(ForeignKey("plays.id"), nullable=False)
    guess_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..5
    guess_text: Mapped[str] = mapped_column(String(255), nullable=False)

    # Null for guess 1 (free-form, no letter feedback). Lists of LetterState / WordCell.
    letter_states: Mapped[list | None] = mapped_column(JSON, nullable=True)
    word_cells: Mapped[list | None] = mapped_column(JSON, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    play: Mapped[Play] = relationship(back_populates="guesses")


class Stats(Base):
    __tablename__ = "stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, unique=True)

    played: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    current_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_streak: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_played_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # {"1": n, ..., "5": n} wins bucketed by winning guess number.
    guess_distribution: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="stats")


# ------------------------------------------------------------------ preferences
class UserCategory(Base):
    """A user's opt-in for a category (BE-015). Absence of any rows = "all categories"."""

    __tablename__ = "user_categories"
    __table_args__ = (
        UniqueConstraint("user_id", "category_id", name="uq_user_category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    user: Mapped[User] = relationship(back_populates="category_prefs")
    category: Mapped[Category] = relationship()


# -------------------------------------------------------------------- practice
class PracticePlay(Base):
    """One practice (non-daily) game. Identified externally by an opaque session token
    so sessions are non-enumerable. Separate from `plays` so the daily invariants and
    the daily streak are never touched (DECISIONS: practice = separate stats)."""

    __tablename__ = "practice_plays"
    __table_args__ = (
        UniqueConstraint("session_token", name="uq_practice_session_token"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_token: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), nullable=False)

    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    guess_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    won_on_guess: Mapped[int | None] = mapped_column(Integer, nullable=True)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped[User] = relationship(back_populates="practice_plays")
    question: Mapped[Question] = relationship()
    guesses: Mapped[list[PracticeGuess]] = relationship(
        back_populates="play", order_by="PracticeGuess.guess_number",
        cascade="all, delete-orphan",
    )


class PracticeGuess(Base):
    __tablename__ = "practice_guesses"
    __table_args__ = (
        UniqueConstraint("practice_play_id", "guess_number", name="uq_practice_guess_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    practice_play_id: Mapped[int] = mapped_column(
        ForeignKey("practice_plays.id"), nullable=False
    )
    guess_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1..5
    guess_text: Mapped[str] = mapped_column(String(255), nullable=False)

    # Null for guess 1 (free-form, no letter feedback). Lists of LetterState / WordCell.
    letter_states: Mapped[list | None] = mapped_column(JSON, nullable=True)
    word_cells: Mapped[list | None] = mapped_column(JSON, nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    play: Mapped[PracticePlay] = relationship(back_populates="guesses")


class PracticeStats(Base):
    """Practice-only aggregate stats. Deliberately has NO streak/last_played_date —
    practice has no daily cadence and must never influence the daily streak."""

    __tablename__ = "practice_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, unique=True)

    played: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wins: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # {"1": n, ..., "5": n} wins bucketed by winning guess number.
    guess_distribution: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    user: Mapped[User] = relationship(back_populates="practice_stats")


# ----------------------------------------------------------------------- topics
class TopicOption(Base):
    """One choice in the GLOBAL topic-request poll (BE-016). The poll holds at most 5
    choices at a time. `norm_name` is the loose-normalized form used for fuzzy matching
    and duplicate detection."""

    __tablename__ = "topic_options"
    __table_args__ = (
        UniqueConstraint("norm_name", name="uq_topic_norm_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    norm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    votes: Mapped[list[TopicVote]] = relationship(
        back_populates="option", cascade="all, delete-orphan"
    )


class TopicVote(Base):
    __tablename__ = "topic_votes"
    __table_args__ = (
        UniqueConstraint("topic_option_id", "user_id", name="uq_topic_vote_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    topic_option_id: Mapped[int] = mapped_column(
        ForeignKey("topic_options.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    option: Mapped[TopicOption] = relationship(back_populates="votes")
