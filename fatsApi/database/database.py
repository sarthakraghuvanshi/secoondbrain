import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    create_engine,
    Column,
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
)
from sqlalchemy.orm import relationship, declarative_base, sessionmaker, Session

from pgvector.sqlalchemy import Vector


   

# -----------------------------
# DB CONFIG
# -----------------------------
# For quick local dev we use SQLite. Replace with your Postgres URL in prod.
DATABASE_URL = "sqlite:///./second_brain.db"

engine = create_engine(DATABASE_URL, future=True)
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    future=True,
)

Base = declarative_base()


# -----------------------------
# ORM MODEL: IngestionJob
# -----------------------------
class IngestionJob(Base):
    __tablename__ = "ingestion_jobs"

    # Primary key - we use the UUID we generate in the API
    id = Column(String, primary_key=True, index=True)

    # Who owns this data
    user_id = Column(String, nullable=False, index=True)

    # "audio" | "document" | "web" | "note" | "image"
    source_type = Column(String, nullable=False, index=True)

    # Optional label like "meeting-notes", "web-article"
    source_label = Column(String, nullable=True)

    # Where to find the raw data
    #   - for file-based sources: file path / blob URI
    #   - for audio/image/document: this is typically the file path
    raw_uri = Column(Text, nullable=True)

    # For web articles
    url = Column(Text, nullable=True)

    # For notes / raw text
    text = Column(Text, nullable=True)

    # Job lifecycle status:
    #   "queued" | "processing" | "completed" | "failed"
    status = Column(String, nullable=False, default="queued", index=True)

    # Optional error info if job fails
    error = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False,
    )


# Optional: create tables automatically in dev
# In production you'd run migrations instead (Alembic etc.)
Base.metadata.create_all(bind=engine)


# -----------------------------
# Helper: get DB session
# -----------------------------
def get_session() -> Session:
    """Simple session helper (sync)."""
    return SessionLocal()


# -----------------------------
# create_ingestion_job
# -----------------------------
def create_ingestion_job(
    *,
    id: str,
    user_id: str,
    source_type: str,
    raw_uri: Optional[str],
    url: Optional[str],
    text: Optional[str],
    source_label: Optional[str],
    status: str = "queued",
) -> IngestionJob:
    """
    Insert a new ingestion job row and return the ORM object.

    This matches how we call it from app.py:

        db.create_ingestion_job(
            id=ingestion_job_id,
            user_id=user_id,
            source_type=source_type,
            raw_uri=raw_uri,
            url=job_url,
            text=job_text,
            source_label=source_label,
            status="queued",
        )
    """
    with get_session() as session:
        job = IngestionJob(
            id=id,
            user_id=user_id,
            source_type=source_type,
            raw_uri=raw_uri,
            url=url,
            text=text,
            source_label=source_label,
            status=status,
        )
        session.add(job)
        session.commit()
        session.refresh(job)
        return job


# -----------------------------
# get_ingestion_job
# -----------------------------
def get_ingestion_job(job_id: str) -> Optional[IngestionJob]:
    """
    Fetch a single ingestion job by primary key.
    Returns None if not found.

    Used in:
      - worker.process_ingestion_job(job_id)
      - GET /ingest/{job_id}/status
    """
    with get_session() as session:
        job = session.get(IngestionJob, job_id)
        return job


# -----------------------------
# update_job_status
# -----------------------------
def update_job_status(job_id: str, status: str) -> None:
    """
    Update only the job.status field.
    Called from worker before/after processing.
    """
    with get_session() as session:
        job = session.get(IngestionJob, job_id)
        if job is None:
            return

        job.status = status
        job.updated_at = datetime.utcnow()
        session.add(job)
        session.commit()


# -----------------------------
# log_ingestion_error (optional)
# -----------------------------
def log_ingestion_error(job_id: str, error: str, traceback_str: str) -> None:
    """
    Store error message + traceback on the job row.

    Used in worker when something explodes, so you can inspect later.
    """
    with get_session() as session:
        job = session.get(IngestionJob, job_id)
        if job is None:
            return

        job.error = error
        job.error_traceback = traceback_str
        job.status = "failed"
        job.updated_at = datetime.utcnow()
        session.add(job)
        session.commit()




class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)

    ingestion_job_id = Column(
        String,
        ForeignKey("ingestion_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )

    title = Column(String, nullable=True)
    original_path = Column(String, nullable=False)
    mime_type = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    # One → Many relationship
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String, nullable=False)

    document_id = Column(
        String,
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
    )

    ingestion_job_id = Column(
        String,
        ForeignKey("ingestion_jobs.id", ondelete="CASCADE"),
        nullable=False,
    )

    page_number = Column(Integer, nullable=True)
    chunk_index = Column(Integer, default=0)

    text = Column(Text, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Chunk → Document relationship
    document = relationship("Document", back_populates="chunks")
    embedding = Column(Vector(1536), nullable=True)
