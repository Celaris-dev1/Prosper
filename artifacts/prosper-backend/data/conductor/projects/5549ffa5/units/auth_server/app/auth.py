import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session
from app.config import settings
from app import models

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password with bcrypt."""
    return pwd_context.hash(password)

def create_token(user_id: int, token_type: str, expires_delta: timedelta) -> tuple[str, str, datetime]:
    """Create a JWT token. Returns (token, jti, expires_at)."""
    jti = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": jti,
        "exp": expire,
        "iat": now,
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti, expire

def create_access_token(user_id: int) -> tuple[str, str, datetime]:
    """Create an access token."""
    return create_token(
        user_id,
        "access",
        timedelta(minutes=settings.access_token_expire_minutes)
    )

def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    """Create a refresh token."""
    return create_token(
        user_id,
        "refresh",
        timedelta(days=settings.refresh_token_expire_days)
    )

def decode_token(token: str, expected_type: Optional[str] = None) -> dict:
    """Decode and validate a JWT. Raises JWTError if invalid."""
    payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    if expected_type and payload.get("type") != expected_type:
        raise JWTError("Invalid token type")
    return payload

def is_token_blacklisted(db: Session, jti: str) -> bool:
    """Check if a token's JTI is in the blacklist."""
    return db.query(models.TokenBlacklist).filter(models.TokenBlacklist.jti == jti).first() is not None

def blacklist_token(db: Session, jti: str, user_id: int, expires_at: datetime):
    """Add a token to the blacklist."""
    entry = models.TokenBlacklist(
        jti=jti,
        user_id=user_id,
        expires_at=expires_at
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry