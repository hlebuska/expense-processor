from __future__ import annotations

import hashlib
import os
from contextlib import suppress
from pathlib import Path
from uuid import UUID, uuid4

import boto3
from expense_processor_db.models import StatementUpload
from fastapi import UploadFile
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import Session

from .models import UploadResponse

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


class InvalidUploadError(Exception):
    pass


def create_upload(file: UploadFile) -> UploadResponse:
    upload_id = uuid4()
    file_key = f"{upload_id}.pdf"
    digest = hashlib.sha256()

    try:
        if Path(file.filename or "").suffix.lower() != ".pdf":
            raise InvalidUploadError("Upload a PDF file.")
        if file.file.read(5) != b"%PDF-":
            raise InvalidUploadError("File is not a valid PDF.")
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
    except InvalidUploadError:
        raise
    except Exception as exc:
        with suppress(Exception):
            S3_CLIENT.delete_object(Bucket=S3_BUCKET, Key=file_key)
        raise RuntimeError("Could not queue the upload.") from exc
    finally:
        file.file.close()

    return UploadResponse(upload_id=upload_id, status="queued")


def find_upload(upload_id: UUID) -> UploadResponse | None:
    with Session(engine) as session:
        upload = session.get(StatementUpload, upload_id)
        if upload is None:
            return None
        return UploadResponse(upload_id=upload.id, status=upload.status)
