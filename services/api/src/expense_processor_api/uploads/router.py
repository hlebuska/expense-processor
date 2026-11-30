from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile

from ..auth.dependencies import CurrentUser
from .error import DuplicateUploadError, InvalidUploadError
from .models import UploadResponse
from .service import create_upload, find_upload, list_uploads

router = APIRouter()


@router.post("/uploads", status_code=202)
def upload_statement(
    current_user: CurrentUser, file: UploadFile = File(...)
) -> UploadResponse:
    try:
        return create_upload(file, current_user.id)
    except DuplicateUploadError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except InvalidUploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/uploads", response_model=list[UploadResponse])
def get_uploads(current_user: CurrentUser) -> list[UploadResponse]:
    return list_uploads(current_user.id)


@router.get("/uploads/{upload_id}", response_model=UploadResponse)
def get_upload(upload_id: UUID, current_user: CurrentUser) -> UploadResponse:
    upload = find_upload(upload_id, current_user.id)
    if upload is None:
        raise HTTPException(status_code=404, detail="Upload not found.")
    return upload
