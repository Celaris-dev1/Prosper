import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
    ALGORITHM = os.getenv("ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./auth.db")
    RATE_LIMIT_LOGIN = int(os.getenv("RATE_LIMIT_LOGIN", "5"))  # per minute
    RATE_LIMIT_REGISTER = int(os.getenv("RATE_LIMIT_REGISTER", "3"))

settings = Settings()