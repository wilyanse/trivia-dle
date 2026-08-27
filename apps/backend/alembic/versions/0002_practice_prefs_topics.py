"""practice, preferences, and topic-poll schema (BE-013 / BE-015 / BE-016)

Revision ID: 0002_practice_prefs_topics
Revises: 0001_initial
Create Date: 2026-08-27

Portable / plain-Postgres schema (also valid on SQLite for tests). Generic column
types only; no extensions. The one added column on an existing table uses a static
server_default so the upgrade is safe on a populated table.
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002_practice_prefs_topics"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # --- preferences (BE-015) ------------------------------------------------
    op.add_column(
        "users",
        sa.Column(
            "allow_repeats",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    op.create_table(
        "user_categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"]),
        sa.UniqueConstraint("user_id", "category_id", name="uq_user_category"),
    )

    # --- practice (BE-013) ---------------------------------------------------
    op.create_table(
        "practice_plays",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("session_token", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("guess_count", sa.Integer(), nullable=False),
        sa.Column("won_on_guess", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"]),
        sa.UniqueConstraint("session_token", name="uq_practice_session_token"),
    )
    op.create_index("ix_practice_plays_user", "practice_plays", ["user_id"])

    op.create_table(
        "practice_guesses",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("practice_play_id", sa.Integer(), nullable=False),
        sa.Column("guess_number", sa.Integer(), nullable=False),
        sa.Column("guess_text", sa.String(length=255), nullable=False),
        sa.Column("letter_states", sa.JSON(), nullable=True),
        sa.Column("word_cells", sa.JSON(), nullable=True),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["practice_play_id"], ["practice_plays.id"]),
        sa.UniqueConstraint(
            "practice_play_id", "guess_number", name="uq_practice_guess_number"
        ),
    )

    op.create_table(
        "practice_stats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("played", sa.Integer(), nullable=False),
        sa.Column("wins", sa.Integer(), nullable=False),
        sa.Column("guess_distribution", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint("user_id", name="uq_practice_stats_user"),
    )

    # --- topics (BE-016) -----------------------------------------------------
    op.create_table(
        "topic_options",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("norm_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_by", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"]),
        sa.UniqueConstraint("norm_name", name="uq_topic_norm_name"),
    )

    op.create_table(
        "topic_votes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("topic_option_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["topic_option_id"], ["topic_options.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.UniqueConstraint("topic_option_id", "user_id", name="uq_topic_vote_user"),
    )


def downgrade() -> None:
    op.drop_table("topic_votes")
    op.drop_table("topic_options")
    op.drop_table("practice_stats")
    op.drop_table("practice_guesses")
    op.drop_index("ix_practice_plays_user", table_name="practice_plays")
    op.drop_table("practice_plays")
    op.drop_table("user_categories")
    op.drop_column("users", "allow_repeats")
