import jwt
import uuid
from datetime import datetime, timedelta, timezone
from passlib.context import CryptContext
from config import settings
from models import User
from database import SessionLocal

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory blacklist for demo; in production use Redis or DB
blacklist = set()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def _create_token(user_id: int, username: str, token_type: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

def create_access_token(user_id: int, username: str) -> str:
    return _create_token(user_id, username, "access", timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

def create_refresh_token(user_id: int, username: str) -> str:
    return _create_token(user_id, username, "refresh", timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS))

def decode_token(token: str, expected_type: str = None) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if expected_type and payload.get("type") != expected_type:
            raise jwt.InvalidTokenError("Invalid token type")
        return payload
    except jwt.ExpiredSignatureError:
        raise jwt.ExpiredSignatureError("Token expired")
    except jwt.InvalidTokenError:
        raise jwt.InvalidTokenError("Invalid token")

def blacklist_token(token: str):
    payload = decode_token(token)
    jti = payload.get("jti")
    if jti:
        blacklist.add(jti)

def is_blacklisted(token: str) -> bool:
    try:
        payload = decode_token(token)
        jti = payload.get("jti")
        return jti in blacklist
    except:
        return False