import json
import logging
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.database import AsyncSessionLocal
from app.services.user_service import get_user_by_id, set_online_status
from app.services.message_service import create_message, mark_messages_as_read
from app.services.group_service import is_group_member, get_user_groups
from app.schemas.schemas import MessageCreate
from app.models.message import MessageType
from app.websocket.manager import manager

logger = logging.getLogger(__name__)


async def websocket_endpoint(websocket: WebSocket, token: str):
    """
    Main WebSocket handler.

    Connect:  ws://localhost:8000/ws?token=<JWT>

    Send messages:
        { "type": "message",    "data": { "content": "Hi", "receiver_id": 2 } }
        { "type": "message",    "data": { "content": "Hi", "group_id": 5 } }
        { "type": "typing",     "data": { "receiver_id": 2 } }
        { "type": "read",       "data": { "sender_id": 2 } }
        { "type": "join_group", "data": { "group_id": 5 } }

    Receive events:
        { "type": "message",      "data": { ... } }
        { "type": "typing",       "data": { "sender_id": 2 } }
        { "type": "read_receipt", "data": { "reader_id": 2 } }
        { "type": "presence",     "data": { "user_id": 2, "is_online": true } }
    """
    # ── Authenticate ─────────────────────────────────────────────
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001, reason="Invalid or expired token")
        return

    user_id = int(payload.get("sub", 0))
    if not user_id:
        await websocket.close(code=4001, reason="Invalid token payload")
        return

    # ── Connect ───────────────────────────────────────────────────
    await manager.connect(websocket, user_id)

    async with AsyncSessionLocal() as db:
        # Mark online
        await set_online_status(db, user_id, True)
        await db.commit()

        # Auto-join all the user's existing groups
        groups = await get_user_groups(db, user_id)
        for group in groups:
            manager.join_group(group.id, user_id)

        # Announce online to everyone
        await manager.broadcast_online_status(user_id, True)

        try:
            while True:
                raw = await websocket.receive_text()

                # Parse JSON
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": "Invalid JSON format"}
                    })
                    continue

                msg_type = data.get("type", "")
                payload_data = data.get("data", {})

                # ── Route message types ───────────────────────────
                if msg_type == "message":
                    await _handle_message(db, user_id, payload_data)

                elif msg_type == "typing":
                    await manager.broadcast_typing(
                        sender_id=user_id,
                        receiver_id=payload_data.get("receiver_id"),
                        group_id=payload_data.get("group_id"),
                    )

                elif msg_type == "read":
                    sender_id = payload_data.get("sender_id")
                    if sender_id:
                        await mark_messages_as_read(db, user_id, int(sender_id))
                        await db.commit()
                        await manager.send_to_user(int(sender_id), {
                            "type": "read_receipt",
                            "data": {"reader_id": user_id},
                        })

                elif msg_type == "join_group":
                    gid = payload_data.get("group_id")
                    if gid and await is_group_member(db, int(gid), user_id):
                        manager.join_group(int(gid), user_id)

                else:
                    await websocket.send_json({
                        "type": "error",
                        "data": {"message": f"Unknown type: {msg_type}"}
                    })

        except WebSocketDisconnect:
            logger.info(f"User {user_id} disconnected normally")
        except Exception as e:
            logger.error(f"WebSocket error (user {user_id}): {e}")
        finally:
            manager.disconnect(user_id)
            await set_online_status(db, user_id, False)
            await db.commit()
            await manager.broadcast_online_status(user_id, False)


async def _handle_message(db: AsyncSession, sender_id: int, data: dict):
    """Save message to DB and deliver via WebSocket."""
    try:
        msg_data = MessageCreate(
            content=data.get("content"),
            message_type=MessageType(data.get("message_type", "text")),
            receiver_id=data.get("receiver_id"),
            group_id=data.get("group_id"),
            reply_to_id=data.get("reply_to_id"),
            file_url=data.get("file_url"),
            file_name=data.get("file_name"),
            file_size=data.get("file_size"),
        )

        message = await create_message(db, sender_id, msg_data)
        await db.commit()

        # Build payload to deliver
        payload = {
            "type": "message",
            "data": {
                "id": message.id,
                "sender_id": message.sender_id,
                "receiver_id": message.receiver_id,
                "group_id": message.group_id,
                "content": message.content,
                "message_type": message.message_type.value,
                "file_url": message.file_url,
                "file_name": message.file_name,
                "file_size": message.file_size,
                "status": message.status.value,
                "reply_to_id": message.reply_to_id,
                "created_at": message.created_at.isoformat(),
                "sender": {
                    "id": message.sender.id,
                    "username": message.sender.username,
                    "full_name": message.sender.full_name,
                    "avatar_url": message.sender.avatar_url,
                },
            },
        }

        # Deliver
        if msg_data.receiver_id:
            # DM: send to receiver AND echo back to sender
            await manager.send_to_user(msg_data.receiver_id, payload)
            await manager.send_to_user(sender_id, payload)
        elif msg_data.group_id:
            # Group: send to all online members
            await manager.send_to_group(msg_data.group_id, payload)

    except Exception as e:
        logger.error(f"_handle_message error: {e}")
        await db.rollback()