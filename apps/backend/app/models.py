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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    plays: Mapped[list[Play]] = relationship(back_populates="user")
    stats: Mapped[Stats] = relationship(back_populates="user", uselist=False)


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
