"""Configuration for the design subagent service."""
import os
from pydantic import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    api_key: str = os.getenv("DESIGN_SUBAGENT_API_KEY", "dev-key-change-me")
    rate_limit_per_minute: int = int(os.getenv("DESIGN_SUBAGENT_RATE_LIMIT", "60"))

    class Config:
        env_prefix = "DESIGN_SUBAGENT_"


settings = Settings()