import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./faction_system.db")
    auth_service_url: str = os.getenv("AUTH_SERVICE_URL", "http://auth-server:8000")
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

    class Config:
        env_file = ".env"

settings = Settings()