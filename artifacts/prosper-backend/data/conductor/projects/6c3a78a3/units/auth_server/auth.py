import os
import time
import uuid
import bcrypt
import jwt
from typing import Dict, Tuple, Optional
from database import TokenBlacklist

SECRET_KEY = os.getenv("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

blacklist = TokenBlacklist()

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

def create_token(user_id: str, username: str, token_type: str, expires_delta: int) -> str:
    now = int(time.time())
    payload = {
        "sub": user_id,
        "username": username,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(user_id: str, username: str) -> str:
    return create_token(user_id, username, "access", ACCESS_TOKEN_EXPIRE_MINUTES * 60)

def create_refresh_token(user_id: str, username: str) -> str:
    return create_token(user_id, username, "refresh", REFRESH_TOKEN_EXPIRE_DAYS * 86400)

def decode_token(token: str, expected_type: Optional[str] = None) -> dict:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise ValueError("Invalid token")
    if expected_type and payload.get("type") != expected_type:
        raise ValueError("Invalid token type")
    if blacklist.is_revoked(payload["jti"]):
        raise ValueError("Token has been revoked")
    return payload

def revoke_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise ValueError("Invalid token")
    blacklist.revoke(payload["jti"], payload["exp"])