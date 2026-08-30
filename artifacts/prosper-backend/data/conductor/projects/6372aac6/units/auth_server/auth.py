import os
import threading
import time
from typing import Dict, Any, Optional

from jose import jwt, JWTError
from passlib.context import CryptContext

# Security configuration from environment
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory token blacklist (production: use Redis)
_blacklist = set()
_blacklist_lock = threading.Lock()

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: Dict[str, Any]) -> str:
    """Create a short-lived JWT access token."""
    to_encode = data.copy()
    expire = time.time() + ACCESS_TOKEN_EXPIRE_MINUTES * 60
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create a long-lived JWT refresh token."""
    to_encode = data.copy()
    expire = time.time() + REFRESH_TOKEN_EXPIRE_DAYS * 86400
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_token(token: str) -> Dict[str, Any]:
    """Decode and validate a JWT token. Raises JWTError on failure."""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

def blacklist_token(token: str) -> None:
    """Add a token to the blacklist."""
    with _blacklist_lock:
        _blacklist.add(token)

def is_token_blacklisted(token: str) -> bool:
    """Check if a token is blacklisted."""
    with _blacklist_lock:
        return token in _blacklist

def get_current_user(token: str) -> Optional[Dict[str, Any]]:
    """
    Validate a token and return the user dict.
    Raises JWTError if invalid or blacklisted.
    """
    if is_token_blacklisted(token):
        raise JWTError("Token has been revoked")
    payload = decode_token(token)
    if payload.get("type") != "access":
        raise JWTError("Not an access token")
    user_id = payload.get("sub")
    if not user_id:
        raise JWTError("Missing subject")
    from database import get_user_by_id
    user = get_user_by_id(int(user_id))
    if not user:
        raise JWTError("User not found")
    return user