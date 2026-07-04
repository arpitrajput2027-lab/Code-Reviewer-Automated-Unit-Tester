"""
Orchestrates the full analysis pipeline: fetch -> chunk -> embed -> store -> analyze.
Runs inside a FastAPI BackgroundTask; updates job status in SQLite at each stage.
"""
import json
import logging

from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.security import decrypt_token
from app.github.fetch_service import fetch_repo_files
from app.github.client import get_repo_head_sha
from app.analysis.chunking import chunk_files
from app.analysis.vectorstore import build_vectorstore, collection_name_for
from app.analysis.chains import generate_repo_summary, review_chunks, compute_score
from app.models.db_models import AnalysisJob, AnalysisResult, Repo, User

logger = logging.getLogger(__name__)


def _update_job(db: Session, job: AnalysisJob, *, status: str = None, stage: str = None,
                 progress: int = None, error: str = None):
    if status:
        job.status = status
    if stage:
        job.current_stage = stage
    if progress is not None:
        job.progress_pct = progress
    if error:
        job.error_message = error
    db.commit()


def run_analysis_pipeline(job_id: str) -> None:
    """Entry point invoked by FastAPI BackgroundTasks. Owns its own DB session
    since it runs outside the request lifecycle."""
    db = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not job:
            logger.error("Analysis job %s not found", job_id)
            return

        repo: Repo = job.repo
        user: User = db.query(User).filter(User.id == job.user_id).first()
        access_token = decrypt_token(user.encrypted_access_token)

        # --- FETCH ---
        _update_job(db, job, status="fetching", stage="Fetching repository files", progress=5)
        commit_sha = get_repo_head_sha(access_token, repo.full_name, repo.default_branch)
        job.commit_sha = commit_sha
        db.commit()

        files = fetch_repo_files(access_token, repo.full_name, repo.default_branch)
        if not files:
            _update_job(db, job, status="failed", stage="Fetching repository files",
                         error="No analyzable files found in repository (after filtering).")
            return
        _update_job(db, job, progress=25)

        # --- CHUNK ---
        _update_job(db, job, status="chunking", stage="Chunking source files", progress=30)
        chunks = chunk_files(files)
        if not chunks:
            _update_job(db, job, status="failed", stage="Chunking source files",
                         error="Chunking produced no usable chunks.")
            return
        _update_job(db, job, progress=45)

        # --- EMBED + STORE ---
        _update_job(db, job, status="embedding", stage="Generating embeddings & storing vectors", progress=50)
        collection_name = collection_name_for(repo.id, commit_sha)
        build_vectorstore(collection_name, chunks)
        job.collection_name = collection_name
        repo.last_analyzed_commit_sha = commit_sha
        db.commit()
        _update_job(db, job, progress=65)

        # --- ANALYZE ---
        _update_job(db, job, status="analyzing", stage="Summarizing project", progress=70)
        summary, tech_stack = generate_repo_summary(chunks)

        _update_job(db, job, stage="Detecting bugs & code issues", progress=85)
        bugs = review_chunks(chunks)

        score = compute_score(chunks, bugs)

        result = AnalysisResult(
            job_id=job.id,
            summary_text=summary,
            score=score,
            bugs_json=json.dumps(bugs),
            tech_stack_json=json.dumps(tech_stack),
        )
        db.add(result)

        import datetime as dt
        job.finished_at = dt.datetime.utcnow()
        _update_job(db, job, status="done", stage="Complete", progress=100)

    except Exception as e:
        logger.exception("Analysis pipeline failed for job %s", job_id)
        try:
            _update_job(db, job, status="failed", stage=job.current_stage if job else "unknown",
                        error=str(e))
        except Exception:
            pass
    finally:
        db.close()
