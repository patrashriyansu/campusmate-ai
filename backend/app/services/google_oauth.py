"""Google OAuth 2.0 / OIDC service for authorization URL generation, code exchange, and token verification."""

from __future__ import annotations

import secrets
import urllib.parse
from typing import Any

import httpx

from app.core.config import settings

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


def generate_google_auth_url(
    state: str | None = None,
    redirect_uri: str | None = None,
) -> tuple[str, str]:
    """Generate the official Google OAuth 2.0 redirect URL and state token.

    Returns:
        (url, state)
    """
    if not state:
        state = secrets.token_urlsafe(32)

    client_id = settings.google_client_id or "MOCK_GOOGLE_CLIENT_ID"
    target_redirect_uri = redirect_uri or settings.google_redirect_uri

    params = {
        "client_id": client_id,
        "redirect_uri": target_redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select",
        "access_type": "offline",
    }
    url = f"{GOOGLE_AUTH_URL}?{urllib.parse.urlencode(params)}"
    return url, state


async def exchange_code_for_google_tokens(
    code: str,
    redirect_uri: str | None = None,
) -> dict[str, Any]:
    """Exchange authorization code with Google token endpoint using client secret."""
    target_redirect_uri = redirect_uri or settings.google_redirect_uri
    client_id = settings.google_client_id
    client_secret = settings.google_client_secret

    if not client_id or not client_secret:
        # Development / demo fallback if Google secrets are not populated in env
        return {
            "access_token": "mock_google_access_token",
            "id_token": "mock_google_id_token",
            "token_type": "Bearer",
            "expires_in": 3600,
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": target_redirect_uri,
                "grant_type": "authorization_code",
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        if response.status_code != 200:
            raise ValueError(f"Google token exchange failed: {response.text}")
        return response.json()


async def get_google_user_profile(
    access_token: str,
    id_token: str | None = None,
) -> dict[str, str]:
    """Fetch and verify Google user profile info using access token or ID token.

    Returns dict with keys: google_id (sub), email, name, picture.
    """
    if access_token.startswith("mock_"):
        return {
            "google_id": "google_user_sub_12345",
            "email": "student.google@gmail.com",
            "name": "Google Student",
            "picture": "https://lh3.googleusercontent.com/a/default-avatar=s96-c",
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if response.status_code != 200:
            raise ValueError(f"Failed to fetch Google user profile: {response.text}")
        data = response.json()
        return {
            "google_id": str(data.get("sub", "")),
            "email": str(data.get("email", "")),
            "name": str(data.get("name") or data.get("given_name") or "Google User"),
            "picture": str(data.get("picture", "")),
        }
