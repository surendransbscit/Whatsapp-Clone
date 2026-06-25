from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from app.models.message import MessageType, MessageStatus
from app.models.group import GroupRole


# ─── Auth Schemas ──────────────────────────────────────────────────────────────
class UserRegister(BaseModel):
    phone_number: str = Field(..., example="+919876543210")
    username: str = Field(..., min_length=3, max_length=50)
    full_name: str = Field(..., min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    password: str = Field(..., min_length=6)


class UserLogin(BaseModel):
    username: str
    password: str


# ─── User Schemas ───────────────────────────────────────────────────────────────
class UserOut(BaseModel):
    id: int
    phone_number: str
    username: str
    full_name: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    status_message: Optional[str] = None
    is_online: bool = False
    last_seen: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    status_message: Optional[str] = None
    email: Optional[EmailStr] = None


# ─── Message Schemas ────────────────────────────────────────────────────────────
class MessageCreate(BaseModel):
    content: Optional[str] = None
    message_type: MessageType = MessageType.TEXT
    receiver_id: Optional[int] = None    # For DM
    group_id: Optional[int] = None       # For group
    reply_to_id: Optional[int] = None
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None


class MessageOut(BaseModel):
    id: int
    sender_id: int
    receiver_id: Optional[int] = None
    group_id: Optional[int] = None
    content: Optional[str] = None
    message_type: MessageType
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    status: MessageStatus
    is_deleted: bool
    reply_to_id: Optional[int] = None
    created_at: datetime
    sender: UserOut

    class Config:
        from_attributes = True


# ─── Group Schemas ──────────────────────────────────────────────────────────────
class GroupCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    description: Optional[str] = None
    member_ids: List[int] = []


class GroupOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    avatar_url: Optional[str] = None
    created_by: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class GroupMemberOut(BaseModel):
    id: int
    user_id: int
    group_id: int
    role: GroupRole
    joined_at: datetime
    user: UserOut

    class Config:
        from_attributes = True


class AddMember(BaseModel):
    user_id: int


# ─── File Schemas ───────────────────────────────────────────────────────────────
class FileOut(BaseModel):
    id: int
    original_name: str
    file_url: str
    mime_type: str
    file_size: int
    file_category: str
    created_at: datetime

    class Config:
        from_attributes = True