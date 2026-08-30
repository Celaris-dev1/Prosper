import os

class Config:
    """Application configuration loaded from environment variables."""
    SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-change-me")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 15))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "auth.db")
    RATE_LIMIT_LOGIN = (int(os.environ.get("RATE_LIMIT_LOGIN", 5)), 60)
    RATE_LIMIT_REGISTER = (int(os.environ.get("RATE_LIMIT_REGISTER", 5)), 60)
    RATE_LIMIT_REFRESH = (int(os.environ.get("RATE_LIMIT_REFRESH", 10)), 60)
    RATE_LIMIT_LOGOUT = (int(os.environ.get("RATE_LIMIT_LOGOUT", 10)), 60)