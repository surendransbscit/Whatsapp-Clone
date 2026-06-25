import logging
from typing import Dict, Set
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Tracks all active WebSocket connections.

    active_connections : { user_id -> WebSocket }
    group_connections  : { group_id -> set of user_ids }
    """

    def __init__(self):
        self.active_connections: Dict[int, WebSocket] = {}
        self.group_connections: Dict[int, Set[int]] = {}

    async def connect(self, websocket: WebSocket, user_id: int):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info(
            f"✅ User {user_id} connected | Total online: {len(self.active_connections)}"
        )

    def disconnect(self, user_id: int):
        self.active_connections.pop(user_id, None)
        for members in self.group_connections.values():
            members.discard(user_id)
        logger.info(
            f"❌ User {user_id} disconnected | Total online: {len(self.active_connections)}"
        )

    def join_group(self, group_id: int, user_id: int):
        if group_id not in self.group_connections:
            self.group_connections[group_id] = set()
        self.group_connections[group_id].add(user_id)

    def leave_group(self, group_id: int, user_id: int):
        if group_id in self.group_connections:
            self.group_connections[group_id].discard(user_id)

    def is_online(self, user_id: int) -> bool:
        return user_id in self.active_connections

    async def send_to_user(self, user_id: int, data: dict):
        """Send JSON data to a specific connected user."""
        ws = self.active_connections.get(user_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception as e:
                logger.error(f"Send error to user {user_id}: {e}")
                self.disconnect(user_id)

    async def send_to_group(
        self, group_id: int, data: dict, exclude_user_id: int = None
    ):
        """Broadcast JSON data to all online members of a group."""
        member_ids = self.group_connections.get(group_id, set())
        for uid in list(member_ids):
            if uid == exclude_user_id:
                continue
            await self.send_to_user(uid, data)

    async def broadcast_typing(
        self,
        sender_id: int,
        receiver_id: int = None,
        group_id: int = None,
    ):
        """Tell the other side that someone is typing."""
        payload = {
            "type": "typing",
            "data": {
                "sender_id": sender_id,
                "receiver_id": receiver_id,
                "group_id": group_id,
            },
        }
        if receiver_id:
            await self.send_to_user(receiver_id, payload)
        elif group_id:
            await self.send_to_group(group_id, payload, exclude_user_id=sender_id)

    async def broadcast_online_status(self, user_id: int, is_online: bool):
        """Tell all other connected users about a presence change."""
        payload = {
            "type": "presence",
            "data": {"user_id": user_id, "is_online": is_online},
        }
        for uid in list(self.active_connections.keys()):
            if uid != user_id:
                await self.send_to_user(uid, payload)


# Single global instance used across the whole app
manager = ConnectionManager()