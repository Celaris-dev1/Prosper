"""Security utilities: password hashing, JWT creation/validation, rate limiting."""
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import uuid4

import jwt
from passlib.context import CryptContext
from slowapi import Limiter
from slowapi.util import get_remote_address

from .config import settings

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)


# JWT utilities
def create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    """Create a JWT token with the given type and expiration."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: int) -> str:
    """Create an access token."""
    expires = timedelta(minutes=settings.access_token_expire_minutes)
    return create_token(user_id, "access", expires)


def create_refresh_token(user_id: int) -> str:
    """Create a refresh token."""
    expires = timedelta(days=settings.refresh_token_expire_days)
    return create_token(user_id, "refresh", expires)


def decode_token(token: str) -> Optional[dict]:
    """Decode and validate a JWT token. Returns payload or None if invalid."""
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None


# Rate limiter
limiter = Limiter(key_func=get_remote_address)