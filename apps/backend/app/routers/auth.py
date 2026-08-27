"""Local auth: email/password + JWT, guest play, and guest->account merge (BE-008)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status
from sqlalchemy import select

from ..deps import CurrentUser, DbSession
from ..models import Play, User
from ..schemas import (
    GuestTokenResponse,
    LoginRequest,
    MergeRequest,
    RefreshRequest,
    SignupRequest,
    TokenResponse,
    UserView,
)
from ..security import (
    create_access_token,
    create_guest_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from ..services import stats as stats_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _tokens_for(user: User) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, is_guest=user.is_guest),
        refresh_token=create_refresh_token(user.id),
        user=UserView.model_validate(user),
    )


def _guest_from_header(authorization: str | None, db: DbSession) -> User | None:
    """Return the guest user referenced by a Bearer token, if it is a valid guest token."""
    if not authorization:
        return None
    parts = authorization.split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    try:
        payload = decode_token(parts[1].strip())
    except Exception:  # noqa: BLE001
        return None
    user = db.get(User, int(payload.get("sub", 0)))
    if user and user.is_guest:
        return user
    return None


@router.post("/guest", response_model=GuestTokenResponse, status_code=status.HTTP_201_CREATED)
def create_guest(db: DbSession) -> GuestTokenResponse:
    """Issue an anonymous guest identity so someone can play without signing up."""
    user = User(is_guest=True)
    db.add(user)
    db.commit()
    db.refresh(user)
    return GuestTokenResponse(
        access_token=create_guest_token(user.id),
        user=UserView.model_validate(user),
    )


@router.post("/signup", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def signup(
    body: SignupRequest,
    db: DbSession,
    authorization: Annotated[str | None, Header()] = None,
) -> TokenResponse:
    """Create an account. If called with a guest token, the guest is upgraded IN PLACE,
    so their existing plays and stats carry over automatically."""
    existing = db.scalar(select(User).where(User.email == body.email.lower()))
    if existing is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")

    guest = _guest_from_header(authorization, db)
    if guest is not None:
        user = guest
        user.is_guest = False
    else:
        user = User()
        db.add(user)

    user.email = body.email.lower()
    user.password_hash = hash_password(body.password)
    user.display_name = body.display_name
    db.commit()
    db.refresh(user)
    return _tokens_for(user)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: DbSession) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if user is None or not user.password_hash or not verify_password(
        body.password, user.password_hash
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    return _tokens_for(user)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: DbSession) -> TokenResponse:
    try:
        payload = decode_token(body.refresh_token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token") from exc
    if payload.get("type") != "refresh":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not a refresh token")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Unknown user")
    return _tokens_for(user)


@router.post("/merge", response_model=TokenResponse)
def merge_guest(
    body: MergeRequest,
    db: DbSession,
    user: CurrentUser,
) -> TokenResponse:
    """Merge a guest's history into the authenticated account.

    Guest plays for days the account has NOT played are moved over; colliding days keep
    the account's own play. Stats are recomputed and the guest identity is removed.
    """
    if user.is_guest:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Cannot merge into a guest account")

    guest = _guest_from_header(f"Bearer {body.guest_token}", db)
    if guest is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid guest token")
    if guest.id == user.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Guest and account are the same user")

    target_puzzle_ids = {
        p.daily_puzzle_id for p in db.scalars(select(Play).where(Play.user_id == user.id))
    }
    for play in db.scalars(select(Play).where(Play.user_id == guest.id)):
        if play.daily_puzzle_id in target_puzzle_ids:
            db.delete(play)  # account already played this day; drop the guest copy
        else:
            play.user_id = user.id
    db.flush()

    stats_service.recompute_stats(db, user)

    if guest.stats:
        db.delete(guest.stats)
    db.delete(guest)
    db.commit()
    db.refresh(user)
    return _tokens_for(user)
