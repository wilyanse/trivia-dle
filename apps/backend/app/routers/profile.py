"""Profile & preferences endpoints (BE-015).

  GET   /api/me          -> the caller's profile + prefs (auth required)
  PATCH /api/me          -> update display name / allow_repeats / opted-in categories
  GET   /api/categories  -> public category catalog with live question counts
"""

from __future__ import annotations

from fastapi import APIRouter

from ..deps import CurrentUser, DbSession
from ..schemas import CategoryView, MeUpdateRequest, MeView
from ..services import profile as profile_service

router = APIRouter(tags=["profile"])


@router.get("/me", response_model=MeView)
def get_me(db: DbSession, user: CurrentUser) -> MeView:
    """The caller's profile + preferences. 401 for anonymous callers (like /api/stats)."""
    return profile_service.build_me_view(db, user)


@router.patch("/me", response_model=MeView)
def patch_me(body: MeUpdateRequest, db: DbSession, user: CurrentUser) -> MeView:
    return profile_service.update_me(db, user, body)


@router.get("/categories", response_model=list[CategoryView])
def get_categories(db: DbSession) -> list[CategoryView]:
    """Public list of seeded categories and their active-question counts."""
    return profile_service.list_categories(db)
