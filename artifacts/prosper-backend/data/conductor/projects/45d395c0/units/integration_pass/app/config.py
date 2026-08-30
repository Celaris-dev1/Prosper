"""
Configuration settings loaded from environment variables.
"""
import os
from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    """Application settings."""
    # Core
    APP_NAME: str = "Coop Arena Shooter"
    DEBUG: bool = Field(default=False, env="DEBUG")
    HOST: str = Field(default="0.0.0.0", env="HOST")
    PORT: int = Field(default=8000, env="PORT")
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")

    # Security
    SECRET_KEY: str = Field(..., env="SECRET_KEY", min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, env="ACCESS_TOKEN_EXPIRE_MINUTES")

    # Database
    DATABASE_URL: str = Field(..., env="DATABASE_URL")

    # CORS
    CORS_ORIGINS: str = Field(default="*", env="CORS_ORIGINS")

    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = Field(default=120, env="RATE_LIMIT_PER_MINUTE")

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()

# Validate that SECRET_KEY is not default placeholder
if settings.SECRET_KEY == "change_me_in_production":
    raise ValueError("SECRET_KEY must be set to a secure value in production.")