"""Authentication API: register, login, me."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models import User
from app.schemas import (
    GoogleAuthCallbackRequest,
    GoogleAuthUrlResponse,
    LoginRequest,
    RegisterRequest,
    SocialLoginRequest,
    TokenResponse,
    UserOut,
)
from app.services.google_oauth import (
    exchange_code_for_google_tokens,
    generate_google_auth_url,
    get_google_user_profile,
)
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


@router.get("/google/url", response_model=GoogleAuthUrlResponse)
def google_auth_url(redirect_uri: str | None = None) -> GoogleAuthUrlResponse:
    """Generate official Google OAuth 2.0 authorization redirect URL and state token."""
    url, state = generate_google_auth_url(redirect_uri=redirect_uri)
    return GoogleAuthUrlResponse(url=url, state=state)


@router.post("/google/callback", response_model=TokenResponse)
async def google_auth_callback(
    body: GoogleAuthCallbackRequest, db: Session = Depends(get_db)
) -> TokenResponse:
    """Exchange authorization code for Google tokens, verify profile, and issue application JWT."""
    try:
        tokens = await exchange_code_for_google_tokens(
            code=body.code, redirect_uri=body.redirect_uri
        )
        access_token = tokens.get("access_token", "")
        id_token = tokens.get("id_token")
        profile = await get_google_user_profile(access_token=access_token, id_token=id_token)

        user = authenticate_or_create_social_user(
            db,
            email=profile["email"],
            full_name=profile["name"],
            provider="google",
            google_id=profile["google_id"],
            avatar_url=profile["picture"],
        )
        return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google authentication failed: {exc}",
        ) from exc


@router.post("/google", response_model=TokenResponse)
def google_login(body: SocialLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Sign in or register using Google OAuth payload."""
    user = authenticate_or_create_social_user(
        db,
        email=body.email,
        full_name=body.full_name,
        provider="google",
        avatar_url=body.avatar_url,
    )
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.post("/facebook", response_model=TokenResponse)
def facebook_login(body: SocialLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Sign in or register using Facebook OAuth payload."""
    user = authenticate_or_create_social_user(
        db,
        email=body.email,
        full_name=body.full_name,
        provider="facebook",
        avatar_url=body.avatar_url,
    )
    return TokenResponse(access_token=issue_token(user), user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    """Return the authenticated user's basic info."""
    return UserOut.model_validate(user)


@router.post("/logout")
def logout() -> dict[str, str]:
    """Logout endpoint to invalidate or clear user session."""
    return {"message": "Successfully logged out"}
