import os
from datetime import timedelta

class Settings:
    """Application settings loaded from environment variables."""
    # In production, SECRET_KEY must be set to a strong, unpredictable value.
    # The default is for development only and is not secure.
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    REFRESH_TOKEN_EXPIRE_DAYS = 7
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./auth.db")

settings = Settings()