from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_, and_, update
from sqlalchemy.orm import selectinload
from typing import List, Optional

from app.models.message import Message, MessageStatus
from app.schemas.schemas import MessageCreate


async def create_message(
    db: AsyncSession, sender_id: int, data: MessageCreate
) -> Message:
    msg = Message(
        sender_id=sender_id,
        receiver_id=data.receiver_id,
        group_id=data.group_id,
        content=data.content,
        message_type=data.message_type,
        file_url=data.file_url,
        file_name=data.file_name,
        file_size=data.file_size,
        reply_to_id=data.reply_to_id,
    )
    db.add(msg)
    await db.flush()

    # Reload with relationships
    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender))
        .where(Message.id == msg.id)
    )
    return result.scalar_one()


async def get_dm_messages(
    db: AsyncSession,
    user1_id: int,
    user2_id: int,
    skip: int = 0,
    limit: int = 50,
) -> List[Message]:
    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender))
        .where(
            or_(
                and_(
                    Message.sender_id == user1_id,
                    Message.receiver_id == user2_id,
                ),
                and_(
                    Message.sender_id == user2_id,
                    Message.receiver_id == user1_id,
                ),
            ),
            Message.is_deleted == False,
        )
        .order_by(Message.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    messages = result.scalars().all()
    return list(reversed(messages))


async def get_group_messages(
    db: AsyncSession,
    group_id: int,
    skip: int = 0,
    limit: int = 50,
) -> List[Message]:
    result = await db.execute(
        select(Message)
        .options(selectinload(Message.sender))
        .where(
            Message.group_id == group_id,
            Message.is_deleted == False,
        )
        .order_by(Message.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    messages = result.scalars().all()
    return list(reversed(messages))


async def mark_messages_as_read(
    db: AsyncSession, receiver_id: int, sender_id: int
):
    await db.execute(
        update(Message)
        .where(
            Message.sender_id == sender_id,
            Message.receiver_id == receiver_id,
            Message.status != MessageStatus.READ,
        )
        .values(status=MessageStatus.READ)
    )


async def delete_message(
    db: AsyncSession, message_id: int, user_id: int
) -> Optional[Message]:
    result = await db.execute(
        select(Message).where(
            Message.id == message_id,
            Message.sender_id == user_id,
        )
    )
    msg = result.scalar_one_or_none()
    if msg:
        msg.is_deleted = True
        msg.content = "This message was deleted"
        await db.flush()
    return msg