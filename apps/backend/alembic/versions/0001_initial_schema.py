"""initial Phase-0 schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-08-26

Portable / plain-Postgres schema (also valid on SQLite for tests). Generic column
types only; no extensions.
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("slug", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("slug", name="uq_categories_slug"),
    )

    op.create_table(
        "questions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("external_id", sa.String(length=120), nullable=True),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("difficulty", sa.String(length=20), nullable=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column("answer_text", sa.String(length=255), nullable=False),
        sa.Column("answer_core", sa.String(length=255), nullable=False),
        sa.Column("answer_lens", sa.JSON(), nullable=False),
        sa.Column("answer_article", sa.String(length=20), nullable=True),
        sa.Column("word_templates", sa.JSON(), nullable=False),
        sa.Column("accepted_answers", sa.JSON(), nullable=False),
        sa.Column("clue_1", sa.Text(), nullable=True),
        sa.Column("clue_2", sa.Text(), nullable=True),
        sa.Column("clue_3", sa.Text(), nullable=True),
        sa.Column("attribution", sa.String(length=255), nullable=True),
        sa.Column("license", sa.String(length=120), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"]),
        sa.UniqueConstraint("source", "external_id", name="uq_question_source_external"),
    )
    op.create_index("ix_questions_active", "questions", ["active"])

    op.create_table(
        "daily_puzzles",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("puzzle_date", sa.Date(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.UniqueConstraint("puzzle_date", name="uq_daily_date"),
        sa.UniqueConstraint("question_id", name="uq_daily_question"),
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("password_hash", sa.String(length=255), nullable=True),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column("is_guest", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "plays",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("daily_puzzle_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("guess_count", sa.Integer(), nullable=False),
        sa.Column("won_on_guess", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["daily_puzzle_id"], ["daily_puzzles.id"]),
        sa.UniqueConstraint("user_id", "daily_puzzle_id", name="uq_play_user_puzzle"),
    )

    op.create_table(
        "guesses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("play_id", sa.Integer(), nullable=False),
        sa.Column("guess_number", sa.Integer(), nullable=False),
        sa.Column("guess_text", sa.String(length=255), nullable=False),
        sa.Column("letter_states", sa.JSON(), nullable=True),
        sa.Column("word_cells", sa.JSON(), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["play_id"], ["plays.id"]),
        sa.UniqueConstraint("play_id", "guess_number", name="uq_guess_play_number"),
    )

    op.create_table(
        "stats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("played", sa.Integer(), nullable=False),
        sa.Column("wins", sa.Integer(), nullable=False),
        sa.Column("current_streak", sa.Integer(), nullable=False),
        sa.Column("max_streak", sa.Integer(), nullable=False),
        sa.Column("last_played_date", sa.Date(), nullable=True),
        sa.Column("guess_distribution", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint("user_id", name="uq_stats_user"),
    )


def downgrade() -> None:
    op.drop_table("stats")
    op.drop_table("guesses")
    op.drop_table("plays")
    op.drop_table("users")
    op.drop_table("daily_puzzles")
    op.drop_index("ix_questions_active", table_name="questions")
    op.drop_table("questions")
    op.drop_table("categories")
