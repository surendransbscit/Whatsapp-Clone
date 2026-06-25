from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.schemas import MessageOut
from app.services.message_service import (
    get_dm_messages,
    get_group_messages,
    delete_message,
    mark_messages_as_read,
)
from app.services.group_service import is_group_member

router = APIRouter(prefix="/messages", tags=["💬 Messages"])


@router.get("/dm/{user_id}", response_model=List[MessageOut])
async def get_dm_history(
    user_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get direct message history with a specific user."""
    messages = await get_dm_messages(db, current_user.id, user_id, skip, limit)
    await mark_messages_as_read(db, current_user.id, user_id)
    return messages


@router.get("/group/{group_id}", response_model=List[MessageOut])
async def get_group_history(
    group_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get message history for a group chat."""
    if not await is_group_member(db, group_id, current_user.id):
        raise HTTPException(status_code=403, detail="You are not a member of this group")
    return await get_group_messages(db, group_id, skip, limit)


@router.delete("/{message_id}")
async def delete_my_message(
    message_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete your own message (marks as deleted, shows 'This message was deleted')."""
    msg = await delete_message(db, message_id, current_user.id)
    if not msg:
        raise HTTPException(
            status_code=404, detail="Message not found or you are not the sender"
        )
    return {"detail": "Message deleted successfully"}