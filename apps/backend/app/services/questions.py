"""Admin question authoring — direct inserts into the `questions` table.

The seed loader (`app/seed/loader.py`) remains the source of truth for the bundled
curated + OTDB content that ships in git. This service is the *runtime* path for
adding questions directly to the database (BE admin API), reusing the exact same
grid-structure, category, and clue-ladder logic so an admin-authored row is
indistinguishable from a seeded one to the selector and grader.
"""

from __future__ import annotations

import hashlib

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..game.normalize import build_structure
from ..models import Question
from ..seed.loader import _auto_clues, _get_or_create_category, _structure_fields

ADMIN_SOURCE = "admin"


class QuestionValidationError(ValueError):
    """Raised when a question cannot be turned into a gradeable row."""


class DuplicateQuestionError(ValueError):
    """Raised when (source, external_id) already exists."""


def _admin_external_id(question_text: str, answer_text: str) -> str:
    """Stable id derived from content, so re-posting the same question is a no-op-able
    duplicate rather than a silent second copy."""
    digest = hashlib.sha256(f"{question_text}::{answer_text}".encode()).hexdigest()
    return f"admin-{digest[:16]}"


def create_question(
    db: Session,
    *,
    category: str,
    question_text: str,
    answer_text: str,
    difficulty: str | None = None,
    accepted_answers: list[str] | None = None,
    clue_1: str | None = None,
    clue_2: str | None = None,
    clue_3: str | None = None,
    external_id: str | None = None,
    attribution: str | None = None,
    license: str | None = None,
    active: bool = True,
) -> Question:
    """Insert one question and return it. Commits on success.

    Grid structure is derived from ``answer_text`` (never trusted from the caller).
    Any clue left unset is filled from the deterministic auto-clue ladder, so every
    row always has three escalating clues. Raises ``QuestionValidationError`` if the
    answer has no gradeable letters, or ``DuplicateQuestionError`` on an id clash.
    """
    answer_text = answer_text.strip()
    question_text = question_text.strip()
    if not question_text:
        raise QuestionValidationError("question_text must not be empty")
    if not build_structure(answer_text).core:
        # Same guard the OTDB importer applies: pure-symbol/number answers (e.g. bare
        # "True"/"False") have nothing to grade and would break the grid.
        raise QuestionValidationError(
            "answer_text has no gradeable letters (need at least one A-Z letter)"
        )

    external_id = external_id or _admin_external_id(question_text, answer_text)
    clash = db.scalar(
        select(Question).where(
            Question.source == ADMIN_SOURCE, Question.external_id == external_id
        )
    )
    if clash is not None:
        raise DuplicateQuestionError(
            f"A question with external_id {external_id!r} already exists"
        )

    auto_1, auto_2, auto_3 = _auto_clues(answer_text)
    category_row = _get_or_create_category(db, category)
    question = Question(
        source=ADMIN_SOURCE,
        external_id=external_id,
        category_id=category_row.id,
        difficulty=difficulty,
        question_text=question_text,
        answer_text=answer_text,
        accepted_answers=accepted_answers or [],
        clue_1=clue_1 or auto_1,
        clue_2=clue_2 or auto_2,
        clue_3=clue_3 or auto_3,
        attribution=attribution,
        license=license,
        active=active,
        **_structure_fields(answer_text),
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return question
