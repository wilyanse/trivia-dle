"""Password hashing (argon2) + JWT issue/verify."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from .config import get_settings

_hasher = PasswordHasher()

TokenType = Literal["access", "refresh", "guest"]


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError, Exception):  # noqa: BLE001
        return False


def _create_token(subject: str, token_type: TokenType, expires: timedelta, **claims: Any) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": str(subject),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + expires).timestamp()),
        "jti": uuid.uuid4().hex,
        **claims,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: int, *, is_guest: bool = False) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        "access",
        timedelta(minutes=settings.access_token_ttl_minutes),
        guest=is_guest,
    )


def create_refresh_token(user_id: int) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id), "refresh", timedelta(days=settings.refresh_token_ttl_days)
    )


def create_guest_token(user_id: int) -> str:
    settings = get_settings()
    return _create_token(
        str(user_id),
        "access",
        timedelta(days=settings.guest_token_ttl_days),
        guest=True,
    )


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
