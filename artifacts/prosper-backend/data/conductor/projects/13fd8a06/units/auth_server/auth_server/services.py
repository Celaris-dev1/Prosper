"""Authentication services: password hashing, JWT creation/validation, token blacklist."""
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional, Dict, Any

from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from .models import User, TokenBlacklist

# Security configuration
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_user(db: Session, email: str, password: str) -> User:
    """Create a new user with a hashed password."""
    hashed = hash_password(password)
    user = User(email=email, hashed_password=hashed)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Verify credentials and return the user if valid."""
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.hashed_password):
        return None
    return user

def _create_token(data: Dict[str, Any], expires_delta: timedelta, token_type: str) -> str:
    """Create a JWT with a unique jti."""
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    jti = str(uuid.uuid4())
    to_encode.update({"exp": expire, "type": token_type, "jti": jti})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(data: Dict[str, Any]) -> str:
    """Create an access token (short-lived)."""
    expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return _create_token(data, expires, "access")

def create_refresh_token(data: Dict[str, Any]) -> str:
    """Create a refresh token (long-lived)."""
    expires = timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    return _create_token(data, expires, "refresh")

def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate a JWT. Returns payload or None if invalid/expired."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

def blacklist_token(db: Session, jti: str, expires_at: datetime, user_id: int) -> None:
    """Add a token to the blacklist."""
    entry = TokenBlacklist(jti=jti, expires_at=expires_at, user_id=user_id)
    db.add(entry)
    db.commit()

def is_token_blacklisted(db: Session, jti: str) -> bool:
    """Check if a token is blacklisted."""
    return db.query(TokenBlacklist).filter(TokenBlacklist.jti == jti).first() is not None