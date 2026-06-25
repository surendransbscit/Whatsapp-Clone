from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.db.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.schemas import GroupCreate, GroupOut, GroupMemberOut, AddMember
from app.services.group_service import (
    create_group, get_group, get_user_groups,
    get_group_members, add_member, remove_member, is_group_member,
)
from app.services.file_service import save_upload

router = APIRouter(prefix="/groups", tags=["👥 Groups"])


@router.post("", response_model=GroupOut, status_code=201)
async def create_new_group(
    data: GroupCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new group chat."""
    return await create_group(db, current_user.id, data)


@router.get("", response_model=List[GroupOut])
async def my_groups(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all groups I am a member of."""
    return await get_user_groups(db, current_user.id)


@router.get("/{group_id}", response_model=GroupOut)
async def get_group_detail(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get group details."""
    if not await is_group_member(db, group_id, current_user.id):
        raise HTTPException(status_code=403, detail="You are not a member of this group")
    group = await get_group(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.get("/{group_id}/members", response_model=List[GroupMemberOut])
async def get_members(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all members of a group."""
    if not await is_group_member(db, group_id, current_user.id):
        raise HTTPException(status_code=403, detail="You are not a member of this group")
    return await get_group_members(db, group_id)


@router.post("/{group_id}/members", status_code=201)
async def add_group_member(
    group_id: int,
    data: AddMember,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new member to the group (admin only)."""
    member = await add_member(db, group_id, data.user_id, current_user.id)
    return {"detail": "Member added successfully", "member_id": member.id}


@router.delete("/{group_id}/members/{user_id}")
async def remove_group_member(
    group_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Remove a member from the group (admin only)."""
    await remove_member(db, group_id, user_id, current_user.id)
    return {"detail": "Member removed successfully"}


@router.delete("/{group_id}/leave")
async def leave_group(
    group_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Leave a group."""
    await remove_member(db, group_id, current_user.id, current_user.id)
    return {"detail": "You have left the group"}


@router.post("/{group_id}/avatar")
async def upload_group_avatar(
    group_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload a group profile picture."""
    if not await is_group_member(db, group_id, current_user.id):
        raise HTTPException(status_code=403, detail="You are not a member of this group")
    group = await get_group(db, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    upload = await save_upload(db, file, current_user.id)
    group.avatar_url = upload.file_url
    await db.flush()
    return {"avatar_url": upload.file_url}