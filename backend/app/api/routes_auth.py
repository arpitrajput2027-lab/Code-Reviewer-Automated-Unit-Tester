"""
GitHub OAuth login/callback routes.
"""
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import encrypt_token, create_session_jwt
from app.auth.github_oauth import build_authorize_url, exchange_code_for_token, fetch_github_user
from app.auth.deps import get_current_user, SESSION_COOKIE_NAME
from app.models.db_models import User
from app.models.schemas import UserOut

router = APIRouter(prefix="/auth/github", tags=["auth"])
settings = get_settings()

STATE_COOKIE_NAME = "ri_oauth_state"


@router.get("/login")
async def github_login(response: Response):
    url, state = build_authorize_url()
    redirect = RedirectResponse(url)
    redirect.set_cookie(
        STATE_COOKIE_NAME, state, httponly=True, samesite="lax", max_age=600,
    )
    return redirect


@router.get("/callback")
async def github_callback(request: Request, code: str, state: str, db: Session = Depends(get_db)):
    expected_state = request.cookies.get(STATE_COOKIE_NAME)
    if not expected_state or expected_state != state:
        raise HTTPException(status_code=400, detail="Invalid OAuth state")

    try:
        access_token = await exchange_code_for_token(code)
        gh_user = await fetch_github_user(access_token)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"GitHub OAuth failed: {e}")

    user = db.query(User).filter(User.github_id == gh_user["id"]).first()
    encrypted = encrypt_token(access_token)

    if user:
        user.encrypted_access_token = encrypted
        user.username = gh_user["login"]
        user.avatar_url = gh_user.get("avatar_url")
    else:
        user = User(
            github_id=gh_user["id"],
            username=gh_user["login"],
            avatar_url=gh_user.get("avatar_url"),
            encrypted_access_token=encrypted,
        )
        db.add(user)
    db.commit()
    db.refresh(user)

    session_jwt = create_session_jwt(user.id, user.username)

    redirect = RedirectResponse(f"{settings.FRONTEND_URL}/repos")
    redirect.delete_cookie(STATE_COOKIE_NAME)
    redirect.set_cookie(
        SESSION_COOKIE_NAME,
        session_jwt,
        httponly=True,
        samesite="lax",
        max_age=settings.JWT_EXPIRE_MINUTES * 60,
    )
    return redirect


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
async def logout():
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE_NAME)
    return response
