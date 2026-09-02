"""Admin write API (BE-018): direct question inserts into the catalog.

Guarded by a shared secret in the ``X-Admin-Key`` header (config ``ADMIN_API_KEY``),
independent of the player JWT auth — question authoring is an operator action, not a
user one. If ``ADMIN_API_KEY`` is unset the whole router responds 503, so the admin
surface is closed by default and only opens when a key is deliberately configured.
"""

from __future__ import annotations

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, status

from ..config import get_settings
from ..deps import DbSession
from ..schemas import (
    BulkQuestionCreate,
    BulkQuestionResult,
    QuestionCreate,
    QuestionView,
)
from ..services import questions as questions_service

router = APIRouter(prefix="/admin", tags=["admin"])


def require_admin(x_admin_key: Annotated[str | None, Header()] = None) -> None:
    """Constant-time check of the admin shared secret. 503 when the API is disabled."""
    settings = get_settings()
    if not settings.admin_api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Admin API is disabled (ADMIN_API_KEY is not set)",
        )
    if not x_admin_key or not secrets.compare_digest(x_admin_key, settings.admin_api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or missing admin key")


def _create_one(db: DbSession, body: QuestionCreate) -> QuestionView:
    question = questions_service.create_question(
        db,
        category=body.category,
        question_text=body.question,
        answer_text=body.answer,
        difficulty=body.difficulty,
        accepted_answers=body.accepted_answers,
        clue_1=body.clue_1,
        clue_2=body.clue_2,
        clue_3=body.clue_3,
        external_id=body.external_id,
        attribution=body.attribution,
        license=body.license,
        active=body.active,
    )
    return QuestionView.from_question(question)


@router.post(
    "/questions",
    response_model=QuestionView,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_question(body: QuestionCreate, db: DbSession) -> QuestionView:
    """Insert one question directly into the catalog."""
    try:
        return _create_one(db, body)
    except questions_service.DuplicateQuestionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except questions_service.QuestionValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc


@router.post(
    "/questions/bulk",
    response_model=BulkQuestionResult,
    status_code=status.HTTP_207_MULTI_STATUS,
    dependencies=[Depends(require_admin)],
)
def create_questions_bulk(body: BulkQuestionCreate, db: DbSession) -> BulkQuestionResult:
    """Insert many questions. Each item is committed independently: a bad row is
    reported in ``errors`` and does not roll back the ones that succeeded."""
    created: list[QuestionView] = []
    errors: list[str] = []
    for index, item in enumerate(body.questions):
        try:
            created.append(_create_one(db, item))
        except (
            questions_service.DuplicateQuestionError,
            questions_service.QuestionValidationError,
        ) as exc:
            db.rollback()
            errors.append(f"{index}: {exc}")
    return BulkQuestionResult(created=created, errors=errors)
