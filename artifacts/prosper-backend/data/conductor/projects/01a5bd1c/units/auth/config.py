import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    secret_key: str = Field(..., env="SECRET_KEY")
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    database_url: str = Field("sqlite:///./auth.db", env="DATABASE_URL")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()