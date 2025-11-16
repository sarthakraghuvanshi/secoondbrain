# db.py (example, adjust to your ORM / raw SQL)
from typing import List, Dict
from uuid import uuid4

from sqlalchemy.orm import Session
from database  import Document, DocumentChunk
from utils.embeddings import get_embedding_for_text

def create_document(
    session: Session,
    *,
    user_id: str,
    ingestion_job_id: str,
    title: str,
    original_path: str,
    mime_type: str | None = None,
) -> Document:
    doc = Document(
        id=str(uuid4()),
        user_id=user_id,
        ingestion_job_id=ingestion_job_id,
        title=title,
        original_path=original_path,
        mime_type=mime_type,
    )
    session.add(doc)
    session.commit()
    session.refresh(doc)
    return doc


def insert_document_chunks(
    session: Session,
    *,
    user_id: str,
    document_id: str,
    ingestion_job_id: str,
    pages: List[Dict],
) -> List[DocumentChunk]:
    """
    pages = [{ 'page_number': int, 'text': '...' }, ...]
    """
    
    chunks: list[DocumentChunk] = []
    for page in pages:
        text = page["text"]
        page_number = page["page_number"]

        chunk = DocumentChunk(
            user_id=user_id,
            document_id=document_id,
            ingestion_job_id=ingestion_job_id,
            page_number=page_number,
            chunk_index=0,
            text=text,
            embedding=get_embedding_for_text(text),
        )
        chunks.append(chunk)

    session.add_all(chunks)
    session.commit()
    return chunks
