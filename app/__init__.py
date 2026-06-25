from fastapi import APIRouter
from app.api.v1.endpoints import auth, users, messages, groups, files

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(messages.router)
api_router.include_router(groups.router)
api_router.include_router(files.router)