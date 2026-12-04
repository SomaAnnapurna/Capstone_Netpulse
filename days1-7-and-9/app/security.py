"""Password hashing and short-lived JWT helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.settings import (
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET_KEY,
)

_password_hasher = PasswordHash.recommended()
_dummy_hash = _password_hasher.hash("netpulse-dummy-password-for-timing-only")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    try:
        return _password_hasher.verify(password, hashed_password)
    except Exception:
        # Malformed hashes must fail closed rather than expose an error to callers.
        return False


def verify_unknown_user_password(password: str) -> None:
    """Do comparable Argon2 work for missing usernames to reduce timing leaks."""
    verify_password(password, _dummy_hash)


def create_access_token(username: str) -> tuple[str, int]:
    if len(JWT_SECRET_KEY.encode("utf-8")) < 32:
        raise ValueError("JWT_SECRET_KEY must contain at least 32 bytes")
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    claims = {
        "sub": username,
        "iat": now,
        "exp": now + expires_delta,
    }
    token = jwt.encode(claims, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> str | None:
    if len(JWT_SECRET_KEY.encode("utf-8")) < 32:
        return None
    try:
        claims = jwt.decode(
            token,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            options={"require": ["sub", "iat", "exp"]},
        )
    except jwt.PyJWTError:
        return None
    subject = claims.get("sub")
    return subject if isinstance(subject, str) and subject else None
