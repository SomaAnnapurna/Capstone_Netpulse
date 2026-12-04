"""Login and current-user endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db.database import get_session
from app.db.models import UserRow
from app.models import LoginRequest, TokenResponse, UserResponse
from app.security import create_access_token, verify_password, verify_unknown_user_password

router = APIRouter(prefix="/auth", tags=["authentication"])
_unauthorized = {"WWW-Authenticate": "Bearer"}


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    session: Annotated[Session, Depends(get_session, scope="function")],
) -> TokenResponse:
    user = session.scalar(select(UserRow).where(UserRow.username == payload.username))
    if user is None:
        verify_unknown_user_password(payload.password)
    valid_password = user is not None and verify_password(
        payload.password, user.hashed_password
    )
    if user is None or not user.is_active or not valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers=_unauthorized,
        )
    try:
        token, expires_in = create_access_token(user.username)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured",
        ) from None
    return TokenResponse(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=UserResponse)
def get_profile(
    user: Annotated[UserRow, Depends(get_current_user)],
) -> UserResponse:
    return UserResponse.model_validate(user)
