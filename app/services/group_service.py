from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List, Optional
from fastapi import HTTPException

from app.models.group import Group, GroupMember, GroupRole
from app.schemas.schemas import GroupCreate


async def create_group(
    db: AsyncSession, creator_id: int, data: GroupCreate
) -> Group:
    group = Group(
        name=data.name,
        description=data.description,
        created_by=creator_id,
    )
    db.add(group)
    await db.flush()

    # Add creator as admin
    admin = GroupMember(
        group_id=group.id,
        user_id=creator_id,
        role=GroupRole.ADMIN,
    )
    db.add(admin)

    # Add other members
    for uid in data.member_ids:
        if uid != creator_id:
            db.add(GroupMember(group_id=group.id, user_id=uid))

    await db.flush()
    await db.refresh(group)
    return group


async def get_group(db: AsyncSession, group_id: int) -> Optional[Group]:
    result = await db.execute(
        select(Group).where(Group.id == group_id, Group.is_active == True)
    )
    return result.scalar_one_or_none()


async def get_user_groups(db: AsyncSession, user_id: int) -> List[Group]:
    result = await db.execute(
        select(Group)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(
            GroupMember.user_id == user_id,
            GroupMember.is_active == True,
            Group.is_active == True,
        )
    )
    return result.scalars().all()


async def get_group_members(
    db: AsyncSession, group_id: int
) -> List[GroupMember]:
    result = await db.execute(
        select(GroupMember)
        .options(selectinload(GroupMember.user))
        .where(
            GroupMember.group_id == group_id,
            GroupMember.is_active == True,
        )
    )
    return result.scalars().all()


async def add_member(
    db: AsyncSession, group_id: int, user_id: int, added_by: int
) -> GroupMember:
    # Only admin can add
    result = await db.execute(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == added_by,
            GroupMember.is_active == True,
        )
    )
    adder = result.scalar_one_or_none()
    if not adder or adder.role != GroupRole.ADMIN:
        raise HTTPException(status_code=403, detail="Only admins can add members")

    # Check already a member
    result = await db.execute(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        if existing.is_active:
            raise HTTPException(status_code=400, detail="User already in group")
        existing.is_active = True
        await db.flush()
        return existing

    member = GroupMember(group_id=group_id, user_id=user_id)
    db.add(member)
    await db.flush()
    await db.refresh(member)
    return member


async def remove_member(
    db: AsyncSession, group_id: int, user_id: int, removed_by: int
):
    # Admin can remove others, anyone can remove themselves (leave)
    if user_id != removed_by:
        result = await db.execute(
            select(GroupMember).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id == removed_by,
                GroupMember.is_active == True,
            )
        )
        remover = result.scalar_one_or_none()
        if not remover or remover.role != GroupRole.ADMIN:
            raise HTTPException(
                status_code=403, detail="Only admins can remove members"
            )

    result = await db.execute(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.is_active == True,
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member.is_active = False
    await db.flush()


async def is_group_member(
    db: AsyncSession, group_id: int, user_id: int
) -> bool:
    result = await db.execute(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
            GroupMember.is_active == True,
        )
    )
    return result.scalar_one_or_none() is not None