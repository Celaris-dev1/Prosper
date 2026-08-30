"""
Configuration management for the Space MMO server.
Loads settings from environment variables with sensible defaults.
"""
import os
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "Space MMO Server"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # Database
    database_url: str = Field(..., env="DATABASE_URL")

    # JWT
    jwt_secret: str = Field(..., env="JWT_SECRET")
    jwt_algorithm: str = "HS256"

    # Rate limiting
    rate_limit_requests: int = 100
    rate_limit_period: int = 60  # seconds

    # CORS (comma-separated list)
    cors_origins: list[str] = ["*"]

    class Config:
        env_file = ".env"
        env_prefix = "SPACE_MMO_"
        case_sensitive = False

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        if isinstance(self.cors_origins, str):
            return [origin.strip() for origin in self.cors_origins.split(",")]
        return self.cors_origins

settings = Settings()