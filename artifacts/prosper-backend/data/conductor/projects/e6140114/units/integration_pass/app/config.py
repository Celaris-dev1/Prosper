"""Application configuration using environment variables."""
from pydantic import BaseSettings, Field

class Settings(BaseSettings):
    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Security
    JWT_SECRET: str = Field(..., env="JWT_SECRET")
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    API_KEY: str = Field(..., env="API_KEY")

    # Database
    DATABASE_URL: str = Field(..., env="DATABASE_URL")
    DB_POOL_SIZE: int = 10

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3000"

    # Feature flags
    ENABLE_DOCS: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()