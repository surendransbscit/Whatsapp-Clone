from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://neondb_owner:npg_5Z2XCYvbzhdT@ep-steep-rice-atatwseb-pooler.c-9.us-east-1.aws.neon.tech/neondb?ssl=require"
    SYNC_DATABASE_URL: str = "postgresql://neondb_owner:npg_5Z2XCYvbzhdT@ep-steep-rice-atatwseb-pooler.c-9.us-east-1.aws.neon.tech/neondb?sslmode=require"
    REDIS_URL: str = "redis://localhost:6379"
    SECRET_KEY: str = "whatsapp-clone-super-secret-key-surendran-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 50
    MAX_VOICE_SIZE_MB: int = 10
    APP_NAME: str = "WhatsApp Clone API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()