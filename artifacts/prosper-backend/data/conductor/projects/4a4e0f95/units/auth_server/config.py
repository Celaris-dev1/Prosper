import os

class Config:
    """Central configuration for the auth service."""
    SECRET_KEY = os.environ.get("AUTH_SECRET_KEY", "dev-secret-change-me")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 15))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", 7))
    DATABASE_PATH = os.environ.get("AUTH_DB_PATH", "auth.db")

    # Rate limits (Flask-Limiter format)
    RATE_LIMIT_REGISTER = os.environ.get("RATE_LIMIT_REGISTER", "5 per minute")
    RATE_LIMIT_LOGIN = os.environ.get("RATE_LIMIT_LOGIN", "10 per minute")
    RATE_LIMIT_REFRESH = os.environ.get("RATE_LIMIT_REFRESH", "10 per minute")
    RATE_LIMIT_LOGOUT = os.environ.get("RATE_LIMIT_LOGOUT", "10 per minute")

    # Username/password constraints
    MIN_USERNAME_LEN = 3
    MAX_USERNAME_LEN = 32
    MIN_PASSWORD_LEN = 8
    MAX_PASSWORD_LEN = 128