from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.schemas import FileOut
from app.services.file_service import save_upload

router = APIRouter(prefix="/files", tags=["📎 Files"])


@router.post("/upload", response_model=FileOut)
async def upload_file(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Upload any file (image, voice note, video, document).

    Returns a file_url that you send in a WebSocket message.

    Flow:
        1. POST /api/v1/files/upload  →  get file_url
        2. Send WebSocket message: { type: 'message', data: { file_url, message_type: 'voice', receiver_id: 2 } }
    """
    return await save_upload(db, file, current_user.id)


@router.post("/avatar", response_model=FileOut)
async def upload_avatar(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload your profile picture."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400, detail="Only image files allowed for avatar"
        )
    upload = await save_upload(db, file, current_user.id)
    current_user.avatar_url = upload.file_url
    await db.flush()
    return upload