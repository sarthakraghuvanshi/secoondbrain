# app.py

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
import os
import shutil

import database.database as db
from worker import process_ingestion_job

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

app = FastAPI(title="Second Brain - Ingestion API")

class IngestResponse(BaseModel):
    ingestion_job_id: str
    message: str


@app.post("/ingest", response_model=IngestResponse, status_code=202)
async def ingest(
    background_tasks: BackgroundTasks,
    user_id: str = Form(...),
    file: Optional[UploadFile] = File(None),
    url: Optional[str] = Form(None),
    text: Optional[str] = Form(None),
    source_label: Optional[str] = Form(None),
):

    # Treat empty strings ("" or whitespace) as not provided
    provided = [
        file is not None,
        bool((url or "").strip()),
        bool((text or "").strip()),
    ]

    # clearer debug output
    print(f"file: {file!r}")
    print(f"url: {url!r}")
    print(f"text: {text!r}")
    print("Provided values:", provided)
    if sum(provided) != 1:
        raise HTTPException(status_code=400, detail="Provide exactly one of file, url, or text")

    ingestion_job_id = str(uuid4())
    source_type = None
    raw_uri = None
    job_url = None
    job_text = None

    # Handle file
    if file is not None:
        ext = os.path.splitext(file.filename or "")[1]
        stored_path = os.path.join(UPLOAD_DIR, f"{ingestion_job_id}{ext}")
        with open(stored_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        raw_uri = stored_path

        # basic type detection
        if file.content_type.startswith("audio"):
            source_type = "audio"
        elif file.content_type.startswith("image"):
            source_type = "image"
        else:
            source_type = "document"

    # Handle URL
    elif url:
        source_type = "web"
        job_url = url

    # Handle note text
    elif text:
        source_type = "note"
        job_text = text

    # Create DB job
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

    background_tasks.add_task(
        process_ingestion_job,
        {
            "ingestion_job_id": ingestion_job_id,
            "kind": source_type,
            "file_path": raw_uri,
            "file_mime_type": file.content_type if file else None,
            "file_original_name": file.filename if file else None,
            "url": job_url,
            "text": job_text,
        },
    )

    return IngestResponse(
        ingestion_job_id=ingestion_job_id,
        message="Ingestion job queued and being processed asynchronously."
    )









@app.get("/ingest/{job_id}/status")
def get_status(job_id: str):
    job = db.get_ingestion_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    return {
        "id": job.id,
        "status": job.status,
        "source_type": job.source_type,
        "error": job.error,
    }
