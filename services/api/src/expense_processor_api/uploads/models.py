from uuid import UUID

from pydantic import BaseModel


class UploadResponse(BaseModel):
    upload_id: UUID
    status: str
