import hashlib
import hmac
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from config import get_settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
settings = get_settings()

# Token blacklist: token -> expiry timestamp (UTC)
_blacklist: Dict[str, float] = {}

# Simple in-memory rate limiter: client_ip -> list of request timestamps
_rate_limiter: Dict[str, List[float]] = {}

# HTTP Bearer security scheme
bearer_scheme = HTTPBearer(auto_error=False)

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)

def _create_token(subject: str, token_type: str, expires_delta: timedelta) -> str:
    """Create a JWT token with the given subject and expiry."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)

def create_access_token(user_id: str) -> str:
    """Create an access token for a user."""
    return _create_token(user_id, "access", timedelta(minutes=settings.access_token_expire_minutes))

def create_refresh_token(user_id: str) -> str:
    """Create a refresh token for a user."""
    return _create_token(user_id, "refresh", timedelta(minutes=settings.refresh_token_expire_minutes))

def decode_token(token: str, expected_type: Optional[str] = None) -> dict:
    """
    Decode and validate a JWT token.
    Raises HTTPException if invalid, expired, or blacklisted.
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if expected_type and payload.get("type") != expected_type:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if is_token_blacklisted(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return payload

def blacklist_token(token: str, expires_at: float) -> None:
    """Add a token to the blacklist with its expiry time."""
    _blacklist[token] = expires_at

def is_token_blacklisted(token: str) -> bool:
    """Check if a token is blacklisted and clean up expired entries."""
    now = time.time()
    # Clean expired entries
    expired = [t for t, exp in _blacklist.items() if exp <= now]
    for t in expired:
        del _blacklist[t]
    return token in _blacklist

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> str:
    """
    FastAPI dependency to extract and validate the current user ID from the Bearer token.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user_id

class RateLimiter:
    """Simple in-memory sliding window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds

    def check(self, client_ip: str) -> None:
        """Raise HTTPException if the client has exceeded the rate limit."""
        now = time.time()
        window_start = now - self.window_seconds
        # Clean old entries for this IP
        if client_ip in _rate_limiter:
            _rate_limiter[client_ip] = [t for t in _rate_limiter[client_ip] if t > window_start]
        else:
            _rate_limiter[client_ip] = []
        if len(_rate_limiter[client_ip]) >= self.max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded",
            )
        _rate_limiter[client_ip].append(now)

# Global rate limiter instance
rate_limiter = RateLimiter(settings.rate_limit_max_requests, settings.rate_limit_window_seconds)

def rate_limit_dependency(request: Request) -> None:
    """FastAPI dependency to apply rate limiting based on client IP."""
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(client_ip)