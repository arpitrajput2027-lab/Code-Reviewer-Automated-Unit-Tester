"""
SQLAlchemy ORM models: User, Repo, AnalysisJob, AnalysisResult.
"""
import datetime as dt

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Float
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    github_id = Column(Integer, unique=True, index=True, nullable=False)
    username = Column(String, nullable=False)
    avatar_url = Column(String, nullable=True)
    encrypted_access_token = Column(Text, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow)

    repos = relationship("Repo", back_populates="owner", cascade="all, delete-orphan")


class Repo(Base):
    __tablename__ = "repos"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    full_name = Column(String, nullable=False)          # e.g. "octocat/hello-world"
    default_branch = Column(String, default="main")
    last_analyzed_commit_sha = Column(String, nullable=True)

    owner = relationship("User", back_populates="repos")
    jobs = relationship("AnalysisJob", back_populates="repo", cascade="all, delete-orphan")


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String, primary_key=True, index=True)  # uuid4 hex
    repo_id = Column(Integer, ForeignKey("repos.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    status = Column(String, default="pending")          # pending|fetching|chunking|embedding|analyzing|done|failed
    current_stage = Column(String, default="queued")
    progress_pct = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)

    commit_sha = Column(String, nullable=True)
    collection_name = Column(String, nullable=True)

    started_at = Column(DateTime, default=dt.datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)

    repo = relationship("Repo", back_populates="jobs")
    result = relationship("AnalysisResult", back_populates="job", uselist=False,
                           cascade="all, delete-orphan")


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, ForeignKey("analysis_jobs.id"), nullable=False, unique=True)

    summary_text = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    bugs_json = Column(Text, nullable=True)       # JSON string: list of {file, line_range, severity, issue, suggestion}
    tech_stack_json = Column(Text, nullable=True)  # JSON string: list of detected technologies

    created_at = Column(DateTime, default=dt.datetime.utcnow)

    job = relationship("AnalysisJob", back_populates="result")
