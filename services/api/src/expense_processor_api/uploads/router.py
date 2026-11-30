from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile

from .errors import InvalidUploadError
from .models import UploadResponse
from .service import create_upload, find_upload

router = APIRouter()


@router.post("/uploads", status_code=202)
def upload_statement(file: UploadFile = File(...)) -> UploadResponse:
    try:
        return create_upload(file)
    except InvalidUploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/uploads/{upload_id}")
def get_upload_status(upload_id: UUID) -> UploadResponse:
    upload = find_upload(upload_id)
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload not found.")
    return upload
