"""
GitHub OAuth App flow (classic OAuth, NOT a GitHub App).
Scope requested: read:user public_repo  (no private repo access needed).
"""
import secrets
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings

settings = get_settings()

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
SCOPES = "read:user public_repo"


def build_authorize_url(state: str | None = None) -> tuple[str, str]:
    """Returns (redirect_url, state) — state should be stashed (e.g. signed cookie) and verified on callback."""
    state = state or secrets.token_urlsafe(24)
    params = {
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.GITHUB_CALLBACK_URL,
        "scope": SCOPES,
        "state": state,
        "allow_signup": "true",
    }
    return f"{AUTHORIZE_URL}?{urlencode(params)}", state


async def exchange_code_for_token(code: str) -> str:
    """Exchanges the OAuth `code` for an access token. Raises on failure."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            TOKEN_URL,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": settings.GITHUB_CALLBACK_URL,
            },
        )
        resp.raise_for_status()
        payload = resp.json()

    if "error" in payload:
        raise ValueError(f"GitHub OAuth error: {payload.get('error_description', payload['error'])}")

    access_token = payload.get("access_token")
    if not access_token:
        raise ValueError("GitHub OAuth response did not include an access_token")
    return access_token


async def fetch_github_user(access_token: str) -> dict:
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/vnd.github+json",
            },
        )
        resp.raise_for_status()
        return resp.json()
