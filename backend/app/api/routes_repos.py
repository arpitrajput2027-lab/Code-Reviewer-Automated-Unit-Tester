"""
Repo listing route — lists the authenticated user's public GitHub repos.
"""
from fastapi import APIRouter, Depends, HTTPException

from app.auth.deps import get_current_user
from app.core.security import decrypt_token
from app.github.client import list_public_repos
from app.models.db_models import User
from app.models.schemas import RepoOut

router = APIRouter(prefix="/repos", tags=["repos"])


@router.get("", response_model=list[RepoOut])
async def get_repos(current_user: User = Depends(get_current_user)):
    access_token = decrypt_token(current_user.encrypted_access_token)
    try:
        repos = list_public_repos(access_token)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to list GitHub repos: {e}")
    return repos
