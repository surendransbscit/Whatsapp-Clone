import os
import uuid
import aiofiles
from fastapi import UploadFile, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.file import FileUpload
from app.core.config import settings

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
ALLOWED_VOICE_TYPES = {"audio/mpeg", "audio/ogg", "audio/wav", "audio/webm", "audio/mp4"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/webm", "video/ogg"}
ALLOWED_FILE_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/zip",
    "text/plain",
}


def get_file_category(mime_type: str) -> str:
    if mime_type in ALLOWED_IMAGE_TYPES:
        return "image"
    if mime_type in ALLOWED_VOICE_TYPES:
        return "voice"
    if mime_type in ALLOWED_VIDEO_TYPES:
        return "video"
    return "file"


async def save_upload(
    db: AsyncSession,
    file: UploadFile,
    uploader_id: int,
) -> FileUpload:
    mime_type = file.content_type or "application/octet-stream"
    category = get_file_category(mime_type)

    # Check file size
    max_bytes = (
        settings.MAX_VOICE_SIZE_MB
        if category == "voice"
        else settings.MAX_FILE_SIZE_MB
    ) * 1024 * 1024

    contents = await file.read()
    if len(contents) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {max_mb} MB",
        )

    # Generate unique filename
    ext = os.path.splitext(file.filename or "upload")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"

    # Save to correct subfolder
    subfolder = f"{settings.UPLOAD_DIR}/{category}s"
    os.makedirs(subfolder, exist_ok=True)
    file_path = os.path.join(subfolder, stored_name)

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(contents)

    file_url = f"/uploads/{category}s/{stored_name}"

    upload = FileUpload(
        uploader_id=uploader_id,
        original_name=file.filename or stored_name,
        stored_name=stored_name,
        file_path=file_path,
        file_url=file_url,
        mime_type=mime_type,
        file_size=len(contents),
        file_category=category,
    )
    db.add(upload)
    await db.flush()
    await db.refresh(upload)
    return upload