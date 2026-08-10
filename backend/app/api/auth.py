"""Authentication API: register, login, me."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, SocialLoginRequest, TokenResponse, UserOut
from app.services.user_service import (
    AuthError,
    authenticate,
    authenticate_or_create_social_user,
    create_user,
    issue_token,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Create an account and return a JWT."""
    try:
        user = create_user(db, email=body.email, password=body.password, full_name=body.full_name)
    except AuthError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Exchange credentials for a JWT."""
    try:
        user = authenticate(db, email=body.email, password=body.password)
    except AuthError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)
        ) from exc
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.post("/google", response_model=TokenResponse)
def google_login(body: SocialLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Sign in or register using Google OAuth credentials."""
    user = authenticate_or_create_social_user(
        db, email=body.email, full_name=body.full_name, provider="google"
    )
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.post("/facebook", response_model=TokenResponse)
def facebook_login(body: SocialLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Sign in or register using Facebook OAuth credentials."""
    user = authenticate_or_create_social_user(
        db, email=body.email, full_name=body.full_name, provider="facebook"
    )
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's basic info."""
    return UserOut.model_validate(user)
