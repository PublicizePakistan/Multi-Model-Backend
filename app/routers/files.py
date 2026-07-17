from typing import List
import uuid
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.files import FileResponse, FileUploadResponse
from app.services.files import upload as file_svc

router = APIRouter(prefix="/files", tags=["Files"])


@router.post("/upload", response_model=FileUploadResponse,
             status_code=201,
             summary="Upload a PDF or image file")
async def upload_file(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await file_svc.process_upload(
        db=db,
        user_id=current_user.id,
        file=file,
    )
    return FileUploadResponse(
        file=FileResponse(**result),
        message="File uploaded and scanned successfully"
    )


@router.get("/", response_model=List[FileResponse],
            summary="List all uploaded files")
async def get_files(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = await file_svc.get_user_files(db, current_user.id)
    return [
        FileResponse(
            id=row.id,
            user_id=row.user_id,
            original_filename=row.original_filename,
            mime_type=row.mime_type,
            size_bytes=row.size_bytes,
            scan_status=row.scan_status,
            processing_status=row.processing_status,
            extracted_text=row.extracted_text,
            public_url=row.public_url,
            created_at=row.created_at,
        )
        for row in rows
    ]


@router.delete("/{file_id}",
               summary="Delete a file")
async def delete_file(
    file_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    fid = uuid.UUID(file_id)
    deleted = await file_svc.delete_user_file(db, current_user.id, fid)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    from app.schemas.common import MessageResponse
    return MessageResponse(message="File deleted successfully")