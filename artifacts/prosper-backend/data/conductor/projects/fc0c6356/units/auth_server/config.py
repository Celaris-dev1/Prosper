import os

class Config:
    """Central configuration for the auth server."""
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")
    JWT_ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRY = 900          # 15 minutes
    REFRESH_TOKEN_EXPIRY = 604800      # 7 days
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "auth.db")
    RATE_LIMIT_LOGIN = "5 per minute"
    RATE_LIMIT_REGISTER = "10 per minute"
    RATE_LIMIT_REFRESH = "10 per minute"
    RATE_LIMIT_LOGOUT = "10 per minute"
    BCRYPT_ROUNDS = 12
    PASSWORD_MIN_LENGTH = 8
    EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"