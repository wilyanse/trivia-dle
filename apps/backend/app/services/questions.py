"""Admin question authoring — direct inserts/edits of the `questions` table.

The seed loader (`app/seed/loader.py`) remains the source of truth for the bundled
curated + OTDB content that ships in git. This service is the *runtime* path for
managing questions directly in the database (BE admin API), reusing the exact same
grid-structure, category, and clue-ladder logic so an admin row is indistinguishable
from a seeded one to the selector and grader.
"""

from __future__ import annotations

import hashlib

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..game.match import levenshtein
from ..game.normalize import build_structure, normalize_loose
from ..models import Question
from ..seed.loader import _auto_clues, _get_or_create_category, _structure_fields

ADMIN_SOURCE = "admin"


class QuestionValidationError(ValueError):
    """Raised when a question cannot be turned into a gradeable row."""


class DuplicateQuestionError(ValueError):
    """Raised when (source, external_id) already exists."""


class NearDuplicateQuestionError(ValueError):
    """Raised when a near-identical question already exists in the same category."""


def _admin_external_id(question_text: str, answer_text: str) -> str:
    """Stable id derived from content, so re-posting the same question is a no-op-able
    duplicate rather than a silent second copy."""
    digest = hashlib.sha256(f"{question_text}::{answer_text}".encode()).hexdigest()
    return f"admin-{digest[:16]}"


def _structure_updates(answer_text: str) -> dict:
    """Grid fields for a (possibly changed) answer — never trusted from the caller."""
    return {"answer_text": answer_text, **_structure_fields(answer_text)}


def find_near_duplicate(
    db: Session, category_id: int, question_text: str, *, exclude_id: int | None = None
) -> Question | None:
    """Backstop dedupe: an existing ACTIVE question in the same category whose text is
    identical or within a small edit distance once loosely normalized.

    This only catches obvious near-copies (e.g. a regenerated question with trivial
    wording changes). Genuine *semantic* duplicates — the same fact asked differently —
    are the generator's job to avoid, which is why the admin API also exposes
    `list_questions` so the caller can feed existing questions into its prompt.
    """
    norm = normalize_loose(question_text)
    if not norm:
        return None
    rows = db.scalars(
        select(Question).where(
            Question.category_id == category_id, Question.active.is_(True)
        )
    )
    for other in rows:
        if exclude_id is not None and other.id == exclude_id:
            continue
        other_norm = normalize_loose(other.question_text)
        if not other_norm:
            continue
        if norm == other_norm:
            return other
        shorter = min(len(norm), len(other_norm))
        # ~1 tolerated edit per 12 chars, floor of 3 — conservative so genuinely
        # different questions that happen to share phrasing are not blocked.
        if levenshtein(norm, other_norm) <= max(3, shorter // 12):
            return other
    return None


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
    allow_similar: bool = False,
) -> Question:
    """Insert one question and return it. Commits on success.

    Grid structure is derived from ``answer_text`` (never trusted from the caller).
    Any clue left unset is filled from the deterministic auto-clue ladder, so every
    row always has three escalating clues. Raises ``QuestionValidationError`` if the
    answer has no gradeable letters, ``DuplicateQuestionError`` on an id clash, or
    ``NearDuplicateQuestionError`` when a near-identical question already exists in the
    category (unless ``allow_similar``).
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

    category_row = _get_or_create_category(db, category)
    if not allow_similar:
        near = find_near_duplicate(db, category_row.id, question_text)
        if near is not None:
            raise NearDuplicateQuestionError(
                f"A near-identical question already exists in {category!r} (id={near.id})"
            )

    auto_1, auto_2, auto_3 = _auto_clues(answer_text)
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


def list_questions(
    db: Session,
    *,
    category: str | None = None,
    source: str | None = None,
    active: bool | None = None,
    limit: int = 100,
    offset: int = 0,
) -> list[Question]:
    """List questions for review/dedupe, newest first. Filter by category name
    (case-insensitive), source, and active flag."""
    stmt = select(Question)
    if category is not None:
        # Match on the category name, case-insensitively, via the relationship.
        from ..models import Category

        stmt = stmt.join(Category, Question.category_id == Category.id).where(
            func.lower(Category.name) == category.strip().lower()
        )
    if source is not None:
        stmt = stmt.where(Question.source == source)
    if active is not None:
        stmt = stmt.where(Question.active.is_(active))
    stmt = stmt.order_by(Question.id.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt))


def get_question(db: Session, question_id: int) -> Question | None:
    return db.get(Question, question_id)


def update_question(db: Session, question: Question, changes: dict) -> Question:
    """Apply a partial update. ``changes`` holds only the fields the caller set.

    Editing ``answer`` recomputes the grid structure. Editing ``category`` resolves or
    creates the target category. Returns the refreshed row.
    """
    if "category" in changes and changes["category"] is not None:
        question.category_id = _get_or_create_category(db, changes["category"]).id
    if "question" in changes and changes["question"] is not None:
        question.question_text = changes["question"].strip()
    if "answer" in changes and changes["answer"] is not None:
        answer_text = changes["answer"].strip()
        if not build_structure(answer_text).core:
            raise QuestionValidationError(
                "answer has no gradeable letters (need at least one A-Z letter)"
            )
        for field, value in _structure_updates(answer_text).items():
            setattr(question, field, value)
    for field in ("difficulty", "clue_1", "clue_2", "clue_3", "active", "accepted_answers"):
        if field in changes:
            setattr(question, field, changes[field])
    db.commit()
    db.refresh(question)
    return question


def delete_question(db: Session, question: Question) -> None:
    db.delete(question)
    db.commit()
