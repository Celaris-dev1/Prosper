import os
import time
import uuid
import bcrypt
import jwt
from typing import Optional

SECRET_KEY = os.getenv("JWT_SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError("JWT_SECRET_KEY environment variable must be set")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# In-memory blacklist: {jti: expiry_timestamp}
_blacklist = {}

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

def _create_token(user_id: int, token_type: str, expires_in: int) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_in
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)

def create_access_token(user_id: int) -> str:
    return _create_token(user_id, "access", ACCESS_TOKEN_EXPIRE_MINUTES * 60)

def create_refresh_token(user_id: int) -> str:
    return _create_token(user_id, "refresh", REFRESH_TOKEN_EXPIRE_DAYS * 86400)

def decode_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        if is_token_revoked(payload["jti"]):
            return None
        return payload
    except jwt.PyJWTError:
        return None

def revoke_token(token: str):
    payload = decode_token(token)
    if payload:
        jti = payload["jti"]
        exp = payload["exp"]
        _blacklist[jti] = exp

def is_token_revoked(jti: str) -> bool:
    if jti in _blacklist:
        if _blacklist[jti] < int(time.time()):
            del _blacklist[jti]
            return False
        return True
    return False

def cleanup_blacklist():
    now = int(time.time())
    expired = [jti for jti, exp in _blacklist.items() if exp < now]
    for jti in expired:
        del _blacklist[jti]