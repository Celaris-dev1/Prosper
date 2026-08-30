import os

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-prod")
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    REFRESH_TOKEN_EXPIRE_DAYS = 7
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./auth.db")
    RATE_LIMIT_LOGIN = "5/minute"
    RATE_LIMIT_REGISTER = "3/minute"
    RATE_LIMIT_REFRESH = "10/minute"
    RATE_LIMIT_LOGOUT = "10/minute"
    RATE_LIMIT_ME = "30/minute"

settings = Settings()