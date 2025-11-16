# worker.py
import traceback
from typing import Dict, Any

# Your vector DB / DB / LLM utils would live in separate modules:
# from pipelines.audio_pipeline import process_audio_file
# from pipelines.document_pipeline import process_document_file
# from pipelines.image_pipeline import process_image_file
# from pipelines.web_pipeline import process_web_url
# from pipelines.text_pipeline import process_raw_text


def _update_status(job_id: str, **fields: Any) -> None:
    """
    Since Redis is removed, we simply print the status update.
    You can later replace this with DB updates or logging.
    """
    print(f"[STATUS] Job {job_id}: {fields}")


def process_ingestion_job(payload: Dict[str, Any]) -> None:
    """
    Main ingestion worker (Redis removed).

    This runs on an RQ worker process and:
    - routes based on kind: file / url / text
    - calls appropriate modality-specific pipeline
    - logs status updates (instead of Redis)
    """
    print(payload)
    job_id = payload.get("ingestion_job_id")
    kind = payload.get("kind")

    try:
        _update_status(job_id, status="processing")

        # -----------------------------
        # Route by kind
        # -----------------------------
        if kind == "document":
            file_path = payload["file_path"]
            mime_type = payload["file_mime_type"] or ""
            original_name = payload["file_original_name"]

            # crude routing by MIME type / extension
            if mime_type.startswith("audio/"):
                # process_audio_file(file_path, job_id=job_id, metadata=payload)
                print(f"[{job_id}] Process audio file: {file_path}")

            elif mime_type in {"application/pdf", "text/markdown"} or original_name.endswith(
                (".pdf", ".md", ".txt", ".docx")
            ):
                # process_document_file(file_path, job_id=job_id, metadata=payload)
                print(f"[{job_id}] Process document file: {file_path}")

            elif mime_type.startswith("image/"):
                # process_image_file(file_path, job_id=job_id, metadata=payload)
                print(f"[{job_id}] Process image file: {file_path}")

            else:
                # fallback to document/text pipeline
                print(f"[{job_id}] Process generic file: {file_path}")

        elif kind == "url":
            url = payload["url"]
            # process_web_url(url, job_id=job_id, metadata=payload)
            print(f"[{job_id}] Process web URL: {url}")

        elif kind == "text":
            text = payload["text"]
            # process_raw_text(text, job_id=job_id, metadata=payload)
            print(f"[{job_id}] Process raw text: {text[:80]}...")

        else:
            raise ValueError(f"Unknown ingestion kind: {kind}")

        # After processing:
        # - extract text
        # - chunk
        # - embed
        # - save into Postgres/pgvector
        # - attach metadata

        _update_status(job_id, status="completed")

    except Exception as e:
        tb = traceback.format_exc()
        _update_status(job_id, status="failed", error=str(e))
        print(tb)
        raise
