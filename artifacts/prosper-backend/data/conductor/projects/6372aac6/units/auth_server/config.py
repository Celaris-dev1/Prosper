from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    database_url: str = "sqlite:///./auth.db"
    rate_limit_requests: int = 10
    rate_limit_period: str = "minute"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()