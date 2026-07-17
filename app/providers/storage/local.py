"""
app/providers/storage/local.py
Local file storage for development.
In production swap this for S3 by changing the provider.
"""
import os
import uuid
import aiofiles
from pathlib import Path

# Local storage folder inside project
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


async def save_file(
    file_bytes: bytes,
    filename: str,
    subfolder: str = "files",
) -> dict:
    """Save file to local storage. Returns storage details."""
    folder = UPLOAD_DIR / subfolder
    folder.mkdir(exist_ok=True)

    # Generate unique filename to prevent conflicts
    ext = Path(filename).suffix
    unique_name = f"{uuid.uuid4()}{ext}"
    file_path = folder / unique_name

    async with aiofiles.open(file_path, 'wb') as f:
        await f.write(file_bytes)

    return {
        "storage_bucket": str(UPLOAD_DIR),
        "storage_key": f"{subfolder}/{unique_name}",
        "public_url": f"/uploads/{subfolder}/{unique_name}",
        "size_bytes": len(file_bytes),
    }


async def delete_file(storage_key: str) -> bool:
    """Delete file from local storage."""
    file_path = UPLOAD_DIR / storage_key
    try:
        if file_path.exists():
            file_path.unlink()
            return True
        return False
    except Exception:
        return False


async def read_file(storage_key: str) -> bytes:
    """Read file from local storage."""
    file_path = UPLOAD_DIR / storage_key
    async with aiofiles.open(file_path, 'rb') as f:
        return await f.read()