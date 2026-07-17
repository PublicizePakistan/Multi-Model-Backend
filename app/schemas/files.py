from typing import Optional
from datetime import datetime
import uuid
from pydantic import BaseModel


class FileResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    original_filename: str
    mime_type: str
    size_bytes: int
    scan_status: str
    processing_status: Optional[str]
    extracted_text: Optional[str]
    public_url: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class FileUploadResponse(BaseModel):
    file: FileResponse
    message: str