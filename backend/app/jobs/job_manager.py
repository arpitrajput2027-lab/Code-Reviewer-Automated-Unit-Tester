"""
Background job creation/tracking helpers. Actual execution is delegated to
FastAPI's BackgroundTasks (no Celery/Redis — sufficient at this scale).
"""
import uuid
import datetime as dt

from sqlalchemy.orm import Session
from fastapi import BackgroundTasks

from app.models.db_models import AnalysisJob, Repo
from app.analysis.pipeline import run_analysis_pipeline


def create_job(db: Session, background_tasks: BackgroundTasks, user_id: int, repo: Repo) -> AnalysisJob:
    job = AnalysisJob(
        id=uuid.uuid4().hex,
        repo_id=repo.id,
        user_id=user_id,
        status="pending",
        current_stage="queued",
        progress_pct=0,
        started_at=dt.datetime.utcnow(),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_analysis_pipeline, job.id)
    return job
