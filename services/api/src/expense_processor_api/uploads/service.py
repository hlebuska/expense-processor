from __future__ import annotations

import hashlib
import logging
from contextlib import suppress
from pathlib import Path
from uuid import UUID, uuid4

import boto3
from expense_processor_db.models import OutboxEvent, StatementUpload
from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..config import settings
from .error import DuplicateUploadError, InvalidUploadError
from .kafka import publish_outbox_event
from .models import UploadResponse

logger = logging.getLogger(__name__)

S3_CLIENT = boto3.client(
    "s3",
    endpoint_url=settings.s3_endpoint_url,
    aws_access_key_id=settings.seaweedfs_access_key,
    aws_secret_access_key=settings.seaweedfs_secret_key,
    region_name="us-east-1",
)


def create_upload(file: UploadFile, user_id: UUID) -> UploadResponse:
    upload_id = uuid4()
    file_name = file.filename or "statement.pdf"
    file_key = f"{upload_id}.pdf"
    digest = hashlib.sha256()
    event_id = uuid4()

    try:
        if Path(file.filename or "").suffix.lower() != ".pdf":
            raise InvalidUploadError("Upload a PDF file.")
        if file.file.read(5) != b"%PDF-":
            raise InvalidUploadError("File is not a valid PDF.")
        file.file.seek(0)
        while chunk := file.file.read(1024 * 1024):
            digest.update(chunk)
        file.file.seek(0)
        file_hash = digest.hexdigest()
        with Session(settings.engine) as session:
            duplicate = session.scalar(
                select(StatementUpload.id).where(
                    StatementUpload.user_id == user_id,
                    StatementUpload.file_hash == file_hash,
                )
            )
        if duplicate is not None:
            raise DuplicateUploadError("This file has already been uploaded.")
        S3_CLIENT.upload_fileobj(file.file, settings.s3_bucket, file_key)

        with Session(settings.engine) as session:
            outbox_event = OutboxEvent(
                id=event_id,
                topic=settings.statement_uploads_topic,
                message_key=str(upload_id),
                payload={
                    "event_type": "statement.uploaded",
                    "event_version": 1,
                    "upload_id": str(upload_id),
                    "file_key": file_key,
                },
                status="pending",
            )
            statement_upload = StatementUpload(
                id=upload_id,
                user_id=user_id,
                file_name=file_name,
                file_key=file_key,
                file_hash=file_hash,
                status="awaiting_queue",
            )
            session.add_all(
                [
                    statement_upload,
                    outbox_event,
                ]
            )
            session.commit()
    except InvalidUploadError:
        raise
    except DuplicateUploadError:
        raise
    except Exception as exc:
        with suppress(Exception):
            S3_CLIENT.delete_object(Bucket=settings.s3_bucket, Key=file_key)
        if isinstance(exc, IntegrityError):
            with Session(settings.engine) as session:
                duplicate = session.scalar(
                    select(StatementUpload.id).where(
                        StatementUpload.user_id == user_id,
                        StatementUpload.file_hash == digest.hexdigest(),
                    )
                )
            if duplicate is not None:
                raise DuplicateUploadError(
                    "This file has already been uploaded."
                ) from exc
        raise RuntimeError("Could not queue the upload.") from exc
    finally:
        file.file.close()

    try:
        publish_outbox_event(event_id)
    except Exception:
        logger.exception("Could not confirm Kafka publication for event %s", event_id)

    upload = find_upload(upload_id, user_id)
    if upload is None:
        raise RuntimeError("Could not retrieve the saved upload.")
    return upload


def find_upload(upload_id: UUID, user_id: UUID) -> UploadResponse | None:
    with Session(settings.engine) as session:
        upload = session.scalar(
            select(StatementUpload).where(
                StatementUpload.id == upload_id,
                StatementUpload.user_id == user_id,
            )
        )
        if upload is None:
            return None
        return UploadResponse(
            upload_id=upload.id, file_name=upload.file_name, status=upload.status
        )


def list_uploads(user_id: UUID) -> list[UploadResponse]:
    with Session(settings.engine) as session:
        uploads = session.scalars(
            select(StatementUpload)
            .where(StatementUpload.user_id == user_id)
            .order_by(StatementUpload.uploaded_at.desc())
        )
        return [
            UploadResponse(
                upload_id=upload.id,
                file_name=upload.file_name,
                status=upload.status,
            )
            for upload in uploads
        ]
