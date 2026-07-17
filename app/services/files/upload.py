"""
app/services/files/upload.py
File upload service — save, scan, extract text.
"""
from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.conversations import Message
from app.providers.storage.local import save_file
from app.providers.scanner.basic import scan_file
from app.models.ai_models import FeatureCost
from fastapi import HTTPException, status, UploadFile


# Supported MIME types
SUPPORTED_TYPES = {
    'application/pdf': 'pdf',
    'image/jpeg':      'image',
    'image/png':       'image',
    'image/gif':       'image',
    'image/webp':      'image',
}


async def extract_pdf_text(file_bytes: bytes) -> Optional[str]:
    """Extract text from PDF file."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text[:10000] if text else None
    except Exception:
        return None


async def process_upload(
    db: AsyncSession,
    user_id: uuid.UUID,
    file: UploadFile,
) -> dict:
    """
    Process a file upload:
    1. Validate file type
    2. Read file bytes
    3. Scan for threats
    4. Save to storage
    5. Extract text if PDF
    6. Save to database
    """
    from app.models.conversations import Message
    from app.database import Base

    # 1. Validate MIME type
    mime_type = file.content_type or ''
    if mime_type not in SUPPORTED_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '{mime_type}' not supported. "
                   f"Supported: PDF, JPEG, PNG, GIF, WEBP"
        )

    # 2. Read file bytes
    file_bytes = await file.read()

    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is empty"
        )

    # 3. Scan file
    scan_result = scan_file(
        file_bytes=file_bytes,
        filename=file.filename or "upload",
        mime_type=mime_type,
    )

    if scan_result["result"] == "infected":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"File rejected: {scan_result['details']}"
        )

    # 4. Save to storage
    storage_info = await save_file(
        file_bytes=file_bytes,
        filename=file.filename or "upload",
        subfolder="files",
    )

    # 5. Extract text if PDF
    extracted_text = None
    page_count = None
    if mime_type == 'application/pdf':
        extracted_text = await extract_pdf_text(file_bytes)
        if extracted_text:
            try:
                import fitz
                doc = fitz.open(stream=file_bytes, filetype="pdf")
                page_count = len(doc)
                doc.close()
            except Exception:
                pass

    # 6. Save to database
    from app.models.conversations import Message as Msg

    # Use a simple table insert via raw model
    from app.database import Base
    import sqlalchemy as sa

    now = datetime.now(timezone.utc)

    # Insert file attachment record
    from sqlalchemy import text
    result = await db.execute(
        text("""
            INSERT INTO file_attachments
            (id, user_id, storage_provider_id, storage_bucket,
             storage_key, public_url, original_filename, mime_type,
             size_bytes, is_processed, processing_status,
             extracted_text, page_count, scan_status, created_at, updated_at)
            VALUES
            (:id, :user_id, :storage_provider_id, :storage_bucket,
             :storage_key, :public_url, :original_filename, :mime_type,
             :size_bytes, :is_processed, :processing_status,
             :extracted_text, :page_count, :scan_status, :created_at, :updated_at)
            RETURNING id, user_id, original_filename, mime_type,
                      size_bytes, scan_status, processing_status,
                      extracted_text, public_url, created_at
        """),
        {
            "id": uuid.uuid4(),
            "user_id": user_id,
            "storage_provider_id": None,
            "storage_bucket": storage_info["storage_bucket"],
            "storage_key": storage_info["storage_key"],
            "public_url": storage_info["public_url"],
            "original_filename": file.filename or "upload",
            "mime_type": mime_type,
            "size_bytes": storage_info["size_bytes"],
            "is_processed": True,
            "processing_status": "complete",
            "extracted_text": extracted_text,
            "page_count": page_count,
            "scan_status": "clean",
            "created_at": now,
            "updated_at": now,
        }
    )

    row = result.fetchone()

    return {
        "id": row.id,
        "user_id": row.user_id,
        "original_filename": row.original_filename,
        "mime_type": row.mime_type,
        "size_bytes": row.size_bytes,
        "scan_status": row.scan_status,
        "processing_status": row.processing_status,
        "extracted_text": row.extracted_text,
        "public_url": row.public_url,
        "created_at": row.created_at,
    }


async def get_user_files(
    db: AsyncSession,
    user_id: uuid.UUID,
):
    """Get all files uploaded by user."""
    from sqlalchemy import text
    result = await db.execute(
        text("""
            SELECT id, user_id, original_filename, mime_type,
                   size_bytes, scan_status, processing_status,
                   extracted_text, public_url, created_at
            FROM file_attachments
            WHERE user_id = :user_id
            AND deleted_at IS NULL
            ORDER BY created_at DESC
        """),
        {"user_id": user_id}
    )
    return result.fetchall()


async def delete_user_file(
    db: AsyncSession,
    user_id: uuid.UUID,
    file_id: uuid.UUID,
) -> bool:
    """Soft delete a file."""
    from sqlalchemy import text
    from datetime import datetime, timezone
    result = await db.execute(
        text("""
            UPDATE file_attachments
            SET deleted_at = :now
            WHERE id = :file_id AND user_id = :user_id
            RETURNING id
        """),
        {
            "now": datetime.now(timezone.utc),
            "file_id": file_id,
            "user_id": user_id,
        }
    )
    return result.fetchone() is not None