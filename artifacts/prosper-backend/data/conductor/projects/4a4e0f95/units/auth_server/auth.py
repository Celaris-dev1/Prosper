import jwt
import bcrypt
import uuid
from datetime import datetime, timedelta, timezone
from config import Config

# In-memory token blacklist (jti set). For production, replace with Redis.
_blacklist = set()

def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password against its bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))

def _create_token(user_id: int, username: str, token_type: str, expires_delta: timedelta) -> str:
    """Create a JWT token with a unique jti."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "username": username,
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + expires_delta
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def create_access_token(user_id: int, username: str) -> str:
    """Create an access token."""
    return _create_token(
        user_id,
        username,
        "access",
        timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES)
    )

def create_refresh_token(user_id: int, username: str) -> str:
    """Create a refresh token."""
    return _create_token(
        user_id,
        username,
        "refresh",
        timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS)
    )

def decode_token(token: str) -> dict:
    """Decode and validate a JWT token. Raises jwt.PyJWTError on failure."""
    return jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])

def add_to_blacklist(jti: str) -> None:
    """Add a token's jti to the blacklist."""
    _blacklist.add(jti)

def is_blacklisted(jti: str) -> bool:
    """Check if a jti is blacklisted."""
    return jti in _blacklist

def get_jti(payload: dict) -> str:
    """Extract jti from a token payload."""
    return payload.get("jti")