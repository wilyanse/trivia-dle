"""Admin write API (BE-018): question authoring + topic lifecycle for the content routine.

Guarded by a shared secret in the ``X-Admin-Key`` header (config ``ADMIN_API_KEY``),
independent of the player JWT auth — question authoring is an operator action, not a
user one. If ``ADMIN_API_KEY`` is unset the whole router responds 503, so the admin
surface is closed by default and only opens when a key is deliberately configured.

The recurring content routine uses these to:
  1. read the previous day's winning topic      -> GET  /admin/topics/standings
  2. see what already exists (avoid duplicates)  -> GET  /admin/questions?category=...
  3. add questions                               -> POST /admin/questions[/bulk]
  4. mark the topic handled                       -> PATCH /admin/topics/{id}
"""

from __future__ import annotations

import secrets
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status

from ..config import get_settings
from ..deps import DbSession
from ..game.selector import utc_today
from ..schemas import (
    BulkQuestionCreate,
    BulkQuestionResult,
    QuestionCreate,
    QuestionUpdate,
    QuestionView,
    TopicStandingsView,
    TopicUpdate,
)
from ..services import questions as questions_service
from ..services import topics as topics_service

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[])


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


AdminGuard = Depends(require_admin)


# ------------------------------------------------------------------- questions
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
        allow_similar=body.allow_similar,
    )
    return QuestionView.from_question(question)


@router.post(
    "/questions",
    response_model=QuestionView,
    status_code=status.HTTP_201_CREATED,
    dependencies=[AdminGuard],
)
def create_question(body: QuestionCreate, db: DbSession) -> QuestionView:
    """Insert one question directly into the catalog."""
    try:
        return _create_one(db, body)
    except questions_service.DuplicateQuestionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except questions_service.NearDuplicateQuestionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except questions_service.QuestionValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc


@router.post(
    "/questions/bulk",
    response_model=BulkQuestionResult,
    status_code=status.HTTP_207_MULTI_STATUS,
    dependencies=[AdminGuard],
)
def create_questions_bulk(body: BulkQuestionCreate, db: DbSession) -> BulkQuestionResult:
    """Insert many questions. Each item is committed independently: a bad or duplicate
    row is reported in ``errors`` and does not roll back the ones that succeeded."""
    created: list[QuestionView] = []
    errors: list[str] = []
    for index, item in enumerate(body.questions):
        try:
            created.append(_create_one(db, item))
        except (
            questions_service.DuplicateQuestionError,
            questions_service.NearDuplicateQuestionError,
            questions_service.QuestionValidationError,
        ) as exc:
            db.rollback()
            errors.append(f"{index}: {exc}")
    return BulkQuestionResult(created=created, errors=errors)


@router.get(
    "/questions",
    response_model=list[QuestionView],
    dependencies=[AdminGuard],
)
def list_questions(
    db: DbSession,
    category: Annotated[str | None, Query()] = None,
    source: Annotated[str | None, Query()] = None,
    active: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[QuestionView]:
    """List questions (newest first). Filter by category name, source, active flag.

    The routine calls this per category before generating so it can pass the existing
    questions into its prompt and avoid producing duplicates."""
    rows = questions_service.list_questions(
        db, category=category, source=source, active=active, limit=limit, offset=offset
    )
    return [QuestionView.from_question(q) for q in rows]


@router.patch(
    "/questions/{question_id}",
    response_model=QuestionView,
    dependencies=[AdminGuard],
)
def update_question(question_id: int, body: QuestionUpdate, db: DbSession) -> QuestionView:
    """Partial update — e.g. deactivate a bad question, or fix a clue."""
    question = questions_service.get_question(db, question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")
    try:
        updated = questions_service.update_question(
            db, question, body.model_dump(exclude_unset=True)
        )
    except questions_service.QuestionValidationError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    return QuestionView.from_question(updated)


@router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[AdminGuard],
)
def delete_question(question_id: int, db: DbSession) -> Response:
    question = questions_service.get_question(db, question_id)
    if question is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Question not found")
    questions_service.delete_question(db, question)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------- topics
@router.get(
    "/topics/standings",
    response_model=TopicStandingsView,
    dependencies=[AdminGuard],
)
def topic_standings(
    db: DbSession,
    day: Annotated[date | None, Query(description="UTC day; defaults to yesterday.")] = None,
) -> TopicStandingsView:
    """Poll standings ranked by votes cast on ``day`` (default: yesterday UTC).
    ``poll[0]`` is that day's winning topic — what to generate questions for."""
    day = day or (utc_today() - timedelta(days=1))
    return topics_service.daily_standings(db, day)


@router.patch(
    "/topics/{option_id}",
    dependencies=[AdminGuard],
)
def update_topic(option_id: int, body: TopicUpdate, db: DbSession) -> dict:
    """Advance a topic's lifecycle (queued -> generating -> live). Live topics stay in
    the poll: a live topic that keeps winning simply signals demand for MORE questions."""
    option = topics_service.set_topic_status(db, option_id, body.status)
    return {"id": option.id, "name": option.name, "status": option.status}
