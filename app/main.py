import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.database import create_tables
from app.db.redis import init_redis, close_redis
from app.api.v1 import api_router
from app.websocket.handler import websocket_endpoint

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ───────────────────────────────────────────────
    logger.info("🚀 Starting WhatsApp Clone API...")

    # Create upload folders (Windows-safe)
    for folder in ["uploads/images", "uploads/voices", "uploads/files", "uploads/videos"]:
        os.makedirs(folder, exist_ok=True)

    # Auto-create all DB tables in Neon PostgreSQL
    await create_tables()

    # Connect to Redis (optional — app works without it)
    await init_redis()

    logger.info("✅ Server is ready!")
    logger.info("📖 Docs  → http://localhost:8000/docs")
    logger.info("🔌 WS   → ws://localhost:8000/ws?token=<jwt>")
    yield

    # ── Shutdown ──────────────────────────────────────────────
    await close_redis()
    logger.info("👋 Server stopped.")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## 💬 WhatsApp Clone Backend API

### Features
- 🔐 JWT Authentication (register / login)
- 💬 Direct Messages (DM)
- 👥 Group Chat
- 🎤 Voice Messages
- 📎 File & Image Sharing
- 🟢 Online Presence
- ✅ Read Receipts
- ⌨️ Typing Indicators
- ⚡ Real-time WebSocket delivery

### WebSocket
Connect to: `ws://localhost:8000/ws?token=YOUR_JWT`
    """,
    lifespan=lifespan,
)

# ── CORS (allow frontend to connect) ──────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve uploaded files as static ────────────────────────────
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# ── REST API routes ────────────────────────────────────────────
app.include_router(api_router)


# ── WebSocket ──────────────────────────────────────────────────
@app.websocket("/ws")
async def ws_endpoint(
    websocket: WebSocket,
    token: str = Query(..., description="JWT token from /api/v1/auth/login"),
):
    await websocket_endpoint(websocket, token)


# ── Health ─────────────────────────────────────────────────────
@app.get("/", tags=["Health"])
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "✅ running",
        "docs": "http://localhost:8000/docs",
        "websocket": "ws://localhost:8000/ws?token=<jwt>",
    }


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "healthy"}