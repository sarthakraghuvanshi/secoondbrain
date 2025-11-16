# pipelines/document_pipeline.py
from typing import Dict, Any
from sqlalchemy.orm import Session

from utils.document_extractor import extract_text_from_document
import database as db  # your db layer

def process_document_file(
    file_path: str,
    job_id: str,
    metadata: Dict[str, Any],
    db_session: Session,
) -> None:
    """
    1. Extract text from the document
    2. Create a `documents` row
    3. Create `document_chunks` rows mapped to user_id & job_id
    """

    user_id = metadata["user_id"]
    original_filename = metadata.get("filename") or file_path.split("/")[-1]
    mime_type = metadata.get("mime_type")

    # 1) Extract raw text by pages
    pages = extract_text_from_document(file_path)

    if not pages:
        # you can update job status to 'no_text_found' etc.
        print(f"No text found in document for job {job_id}")
        return

    # 2) Create a `documents` row
    document = db.create_document(
        session=db_session,
        user_id=user_id,
        ingestion_job_id=job_id,
        title=original_filename,
        original_path=file_path,
        mime_type=mime_type,
    )

    # 3) Insert chunks (one per page, or further split inside helper)
    db.insert_document_chunks(
        session=db_session,
        user_id=user_id,
        document_id=document.id,
        ingestion_job_id=job_id,
        pages=pages,
    )

    # At this point all text is stored and mapped to user_id + job_id
