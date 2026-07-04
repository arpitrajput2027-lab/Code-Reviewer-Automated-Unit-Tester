"""
Analysis routes: start job, poll status, fetch result, RAG Q&A over an
analyzed repo.
"""
import datetime as dt
import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user
from app.core.config import get_settings
from app.core.db import get_db
from app.core.security import decrypt_token
from app.github.client import repo_exists_and_public
from app.jobs.job_manager import create_job
from app.models.db_models import AnalysisJob, AnalysisResult, Repo, User
from app.models.schemas import (
    AnalysisResultResponse, AskRequest, AskResponse, BugItem,
    JobStatusResponse, StartAnalysisRequest, StartAnalysisResponse,
)
from app.analysis.vectorstore import load_vectorstore
from app.analysis.chains import answer_question

router = APIRouter(prefix="/analysis", tags=["analysis"])
settings = get_settings()


def _check_rate_limit(db: Session, user_id: int):
    window_start = dt.datetime.utcnow() - dt.timedelta(hours=1)
    count = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.user_id == user_id, AnalysisJob.started_at >= window_start)
        .count()
    )
    if count >= settings.ANALYSIS_RATE_LIMIT_PER_HOUR:
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit exceeded: max {settings.ANALYSIS_RATE_LIMIT_PER_HOUR} analyses/hour.",
        )


@router.post("/start", response_model=StartAnalysisResponse)
async def start_analysis(
    body: StartAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _check_rate_limit(db, current_user.id)

    access_token = decrypt_token(current_user.encrypted_access_token)
    if not repo_exists_and_public(access_token, body.repo_full_name):
        raise HTTPException(status_code=404, detail="Repository not found or is not public")

    repo = db.query(Repo).filter(
        Repo.user_id == current_user.id, Repo.full_name == body.repo_full_name
    ).first()
    if not repo:
        repo = Repo(user_id=current_user.id, full_name=body.repo_full_name, default_branch="main")
        db.add(repo)
        db.commit()
        db.refresh(repo)

    job = create_job(db, background_tasks, current_user.id, repo)
    return StartAnalysisResponse(job_id=job.id)


@router.get("/status/{job_id}", response_model=JobStatusResponse)
async def get_status(job_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return JobStatusResponse(
        job_id=job.id,
        status=job.status,
        current_stage=job.current_stage,
        progress_pct=job.progress_pct,
        error_message=job.error_message,
    )


@router.get("/result/{job_id}", response_model=AnalysisResultResponse)
async def get_result(job_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "done":
        raise HTTPException(status_code=409, detail=f"Job is not complete yet (status={job.status})")

    result = db.query(AnalysisResult).filter(AnalysisResult.job_id == job_id).first()
    if not result:
        raise HTTPException(status_code=404, detail="Result not found")

    bugs = [BugItem(**b) for b in json.loads(result.bugs_json or "[]")]
    tech_stack = json.loads(result.tech_stack_json or "[]")

    return AnalysisResultResponse(
        job_id=job_id,
        summary=result.summary_text,
        score=result.score,
        bugs=bugs,
        tech_stack=tech_stack,
    )


@router.post("/ask", response_model=AskResponse)
async def ask_question(body: AskRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    job = db.query(AnalysisJob).filter(AnalysisJob.id == body.job_id, AnalysisJob.user_id == current_user.id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    if job.status != "done" or not job.collection_name:
        raise HTTPException(status_code=409, detail="Repo analysis is not complete yet")

    try:
        vectorstore = load_vectorstore(job.collection_name)
        answer, sources = answer_question(vectorstore, body.question)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Failed to answer question: {e}")

    return AskResponse(answer=answer, sources=sources)
