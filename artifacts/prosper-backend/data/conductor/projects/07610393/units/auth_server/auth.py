import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from typing import Optional
from config import settings
from models import SessionLocal, TokenBlacklist

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))

def create_access_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": str(user_id), "exp": expire, "type": "access"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {"sub": str(user_id), "exp": expire, "type": "refresh"}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if is_token_blacklisted(token):
            raise jwt.InvalidTokenError("Token has been revoked")
        return payload
    except jwt.PyJWTError:
        raise

def blacklist_token(token: str) -> None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc).replace(tzinfo=None)
    except jwt.PyJWTError:
        # If token is invalid, we still blacklist it to prevent reuse
        expires_at = datetime.utcnow() + timedelta(days=1)
    db = SessionLocal()
    try:
        entry = TokenBlacklist(token=token, expires_at=expires_at)
        db.add(entry)
        db.commit()
    finally:
        db.close()

def is_token_blacklisted(token: str) -> bool:
    db = SessionLocal()
    try:
        return db.query(TokenBlacklist).filter(TokenBlacklist.token == token).first() is not None
    finally:
        db.close()