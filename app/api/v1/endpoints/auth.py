from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.schemas.schemas import UserRegister, UserLogin, Token
from app.services.user_service import (
    create_user, authenticate_user,
    get_user_by_username, get_user_by_phone,
)
from app.core.security import create_access_token

router = APIRouter(prefix="/auth", tags=["🔐 Authentication"])


@router.post("/register", response_model=Token, status_code=201)
async def register(data: UserRegister, db: AsyncSession = Depends(get_db)):
    """Register a new user account."""
    if await get_user_by_username(db, data.username):
        raise HTTPException(
            status_code=400, detail="Username already taken"
        )
    if await get_user_by_phone(db, data.phone_number):
        raise HTTPException(
            status_code=400, detail="Phone number already registered"
        )
    user = await create_user(db, data)
    token = create_access_token({"sub": str(user.id)})
    return Token(access_token=token, user=user)


@router.post("/login", response_model=Token)
async def login(data: UserLogin, db: AsyncSession = Depends(get_db)):
    """Login and receive a JWT token."""
    user = await authenticate_user(db, data.username, data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token({"sub": str(user.id)})
    return Token(access_token=token, user=user)