import bcrypt
import jwt
from datetime import datetime, timedelta, timezone
from functools import wraps
from fastapi import HTTPException, Request
from .config import settings
from .database import SessionLocal
from .models import TokenBlacklist

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_refresh_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

def blacklist_token(token: str, expires_at: datetime):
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

# Simple in-memory rate limiter
_rate_limit_store = {}

def rate_limit(requests: int = None, window_seconds: int = None):
    if requests is None:
        requests = settings.RATE_LIMIT_REQUESTS
    if window_seconds is None:
        window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS

    def decorator(func):
        @wraps(func)
        async def wrapper(request: Request, *args, **kwargs):
            client_ip = request.client.host
            now = datetime.now(timezone.utc)
            key = f"{client_ip}:{func.__name__}"
            timestamps = _rate_limit_store.get(key, [])
            # Remove timestamps older than window
            timestamps = [ts for ts in timestamps if (now - ts).total_seconds() < window_seconds]
            if len(timestamps) >= requests:
                raise HTTPException(status_code=429, detail="Rate limit exceeded")
            timestamps.append(now)
            _rate_limit_store[key] = timestamps
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator