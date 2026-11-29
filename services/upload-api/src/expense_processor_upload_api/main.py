"""HTTP API for durable statement uploads."""

from __future__ import annotations

import hashlib
import os
from contextlib import suppress
from pathlib import Path
from uuid import UUID, uuid4

import boto3
import uvicorn
from expense_processor_db.models import StatementUpload
from fastapi import FastAPI, File, HTTPException, UploadFile
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

S3_BUCKET = os.getenv("S3_BUCKET", "statements")
S3_CLIENT = boto3.client(
    "s3",
    endpoint_url=os.getenv("S3_ENDPOINT_URL", "http://localhost:8333"),
    aws_access_key_id=os.getenv("SEAWEEDFS_ACCESS_KEY", "expense_processor"),
    aws_secret_access_key=os.getenv("SEAWEEDFS_SECRET_KEY", "expense_processor_local"),
    region_name="us-east-1",
)
DATABASE_URL = URL.create(
    "postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "expense_processor"),
    password=os.getenv("POSTGRES_PASSWORD", "expense_processor"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=int(os.getenv("POSTGRES_PORT", "5434")),
    database=os.getenv("POSTGRES_DB", "expense_processor"),
)
engine = create_engine(DATABASE_URL)
app = FastAPI(title="Expense Processor Upload API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/uploads", status_code=202)
def upload_statement(file: UploadFile = File(...)) -> dict[str, str]:
    if Path(file.filename or "").suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Upload a PDF file.")

    upload_id = uuid4()
    file_key = f"{upload_id}.pdf"
    digest = hashlib.sha256()

    try:
        if file.file.read(5) != b"%PDF-":
            raise HTTPException(status_code=400, detail="File is not a valid PDF.")
        file.file.seek(0)
        while chunk := file.file.read(1024 * 1024):
            digest.update(chunk)
        file.file.seek(0)
        S3_CLIENT.upload_fileobj(file.file, S3_BUCKET, file_key)

        with Session(engine) as session:
            session.add(
                StatementUpload(
                    id=upload_id,
                    file_key=file_key,
                    file_hash=digest.hexdigest(),
                    status="queued",
                )
            )
            session.commit()
    except HTTPException:
        raise
    except Exception as exc:
        with suppress(Exception):
            S3_CLIENT.delete_object(Bucket=S3_BUCKET, Key=file_key)
        raise HTTPException(
            status_code=503, detail="Could not queue the upload."
        ) from exc
    finally:
        file.file.close()

    return {"upload_id": str(upload_id), "status": "queued"}


@app.get("/uploads/{upload_id}")
def get_upload_status(upload_id: UUID) -> dict[str, str]:
    with Session(engine) as session:
        upload = session.get(StatementUpload, upload_id)
        if upload is None:
            raise HTTPException(status_code=404, detail="Upload not found.")
        return {"upload_id": str(upload.id), "status": upload.status}


def run() -> None:
    uvicorn.run("expense_processor_upload_api.main:app", host="0.0.0.0", port=8001)
