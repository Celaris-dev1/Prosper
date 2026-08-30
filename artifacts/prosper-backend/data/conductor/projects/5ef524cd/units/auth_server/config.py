import os

class Config:
    """Central configuration loaded from environment variables."""
    SECRET_KEY = os.environ.get("AUTH_SECRET_KEY", "dev-secret-change-me")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    DATABASE_PATH = os.environ.get("AUTH_DATABASE_PATH", "auth.db")
    RATE_LIMIT_REQUESTS = int(os.environ.get("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))
    BLACKLIST_CLEANUP_INTERVAL = int(os.environ.get("BLACKLIST_CLEANUP_INTERVAL", "300"))