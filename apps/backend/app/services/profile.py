"""Profile & preferences service (BE-015).

Reads/writes the caller's display name, `allow_repeats` flag, and opted-in category
set, plus the public category catalog with live question counts.
"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Category, Question, User, UserCategory
from ..schemas import CategoryView, MeUpdateRequest, MeView


def _opted_in_names(user: User) -> list[str]:
    return sorted(uc.category.name for uc in user.category_prefs if uc.category)


def build_me_view(db: Session, user: User) -> MeView:
    return MeView(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        is_guest=user.is_guest,
        allow_repeats=user.allow_repeats,
        categories=_opted_in_names(user),
    )


def update_me(db: Session, user: User, body: MeUpdateRequest) -> MeView:
    if body.display_name is not None:
        user.display_name = body.display_name
    if body.allow_repeats is not None:
        user.allow_repeats = body.allow_repeats
    if body.categories is not None:
        _replace_category_prefs(db, user, body.categories)

    db.commit()
    db.refresh(user)
    return build_me_view(db, user)


def _replace_category_prefs(db: Session, user: User, names: list[str]) -> None:
    """Replace the user's opt-in set with the given category names (case-insensitive).
    Unknown names are ignored so a stale FE list can't 500 the request."""
    wanted = {n.strip().lower() for n in names if n.strip()}
    resolved = (
        list(
            db.scalars(
                select(Category).where(func.lower(Category.name).in_(wanted))
            )
        )
        if wanted
        else []
    )

    # Drop existing prefs, then add the resolved set.
    for uc in list(user.category_prefs):
        db.delete(uc)
    db.flush()
    for category in resolved:
        db.add(UserCategory(user_id=user.id, category_id=category.id))
    db.flush()


def list_categories(db: Session) -> list[CategoryView]:
    """Seeded categories with their count of active questions (public)."""
    rows = db.execute(
        select(Category.name, func.count(Question.id))
        .outerjoin(
            Question, (Question.category_id == Category.id) & (Question.active.is_(True))
        )
        .group_by(Category.id, Category.name)
        .order_by(Category.name)
    ).all()
    return [CategoryView(name=name, count=count) for name, count in rows]
