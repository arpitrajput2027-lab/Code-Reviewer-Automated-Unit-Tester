"""
Pydantic request/response schemas for all API endpoints.
"""
from typing import Optional
from pydantic import BaseModel


class UserOut(BaseModel):
    id: int
    username: str
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class RepoOut(BaseModel):
    full_name: str
    description: Optional[str] = None
    default_branch: str
    stargazers_count: int = 0
    language: Optional[str] = None
    updated_at: Optional[str] = None


class StartAnalysisRequest(BaseModel):
    repo_full_name: str


class StartAnalysisResponse(BaseModel):
    job_id: str


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    current_stage: str
    progress_pct: int
    error_message: Optional[str] = None


class BugItem(BaseModel):
    file: str
    line_range: str
    severity: str
    issue: str
    suggestion: str


class AnalysisResultResponse(BaseModel):
    job_id: str
    summary: Optional[str] = None
    score: Optional[float] = None
    bugs: list[BugItem] = []
    tech_stack: list[str] = []


class AskRequest(BaseModel):
    job_id: str
    question: str


class AskResponse(BaseModel):
    answer: str
    sources: list[str] = []
