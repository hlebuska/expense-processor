from uuid import UUID

from pydantic import BaseModel


class UploadResponse(BaseModel):
    upload_id: UUID
    file_name: str
    status: str
