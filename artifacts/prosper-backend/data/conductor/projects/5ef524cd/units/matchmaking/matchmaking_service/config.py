import os
from pydantic import BaseSettings

class Settings(BaseSettings):
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    matchmaking_interval: int = int(os.getenv("MATCHMAKING_INTERVAL", "5"))
    elo_k_factor: int = int(os.getenv("ELO_K_FACTOR", "32"))
    elo_tolerance: int = int(os.getenv("ELO_TOLERANCE", "100"))
    match_size: int = int(os.getenv("MATCH_SIZE", "2"))
    auth_service_url: str = os.getenv("AUTH_SERVICE_URL", "http://auth-server:8000")

    class Config:
        env_file = ".env"

settings = Settings()