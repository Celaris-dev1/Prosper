import os
from datetime import timedelta

class Config:
    """Central configuration for the auth service."""
    SECRET_KEY = os.environ.get("AUTH_SECRET_KEY", "dev-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.environ.get("JWT_ACCESS_EXPIRES_MINUTES", 15)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.environ.get("JWT_REFRESH_EXPIRES_DAYS", 30)))
    JWT_BLACKLIST_ENABLED = True
    JWT_BLACKLIST_TOKEN_CHECKS = ["access", "refresh"]

    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URI", "sqlite:///auth.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Rate limits: (limit, period) per endpoint
    RATE_LIMITS = {
        "register": os.environ.get("REGISTER_RATE_LIMIT", "5 per minute"),
        "login": os.environ.get("LOGIN_RATE_LIMIT", "5 per minute"),
        "refresh": os.environ.get("REFRESH_RATE_LIMIT", "10 per minute"),
        "logout": os.environ.get("LOGOUT_RATE_LIMIT", "10 per minute"),
    }