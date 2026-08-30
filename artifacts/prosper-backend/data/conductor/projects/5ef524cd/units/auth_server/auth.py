import jwt
import bcrypt
from datetime import datetime, timedelta, timezone
from config import Config
from db import get_user_by_username, create_user

# In-memory token blacklist: token -> expiry timestamp
_blacklist = {}

def hash_password(password: str) -> str:
    """Hash a password with bcrypt."""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against a bcrypt hash."""
    return bcrypt.checkpw(password.encode("utf-8"), hashed.encode("utf-8"))

def _create_token(user_id: int, token_type: str, expires_delta: timedelta) -> str:
    """Create a JWT token with type and expiry."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def create_access_token(user_id: int) -> str:
    """Create a short-lived access token."""
    return _create_token(user_id, "access", timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES))

def create_refresh_token(user_id: int) -> str:
    """Create a long-lived refresh token."""
    return _create_token(user_id, "refresh", timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS))

def decode_token(token: str, expected_type: str = None) -> dict:
    """
    Decode and validate a JWT token.
    Raises jwt.PyJWTError if invalid/expired.
    Raises ValueError if token is blacklisted.
    """
    # Check blacklist first
    if token in _blacklist:
        raise ValueError("Token has been revoked")
    payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
    if expected_type and payload.get("type") != expected_type:
        raise ValueError(f"Expected token type {expected_type}, got {payload.get('type')}")
    return payload

def blacklist_token(token: str):
    """Add a token to the blacklist with its expiry time."""
    try:
        payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        exp = payload.get("exp")
        if exp:
            _blacklist[token] = exp
    except jwt.PyJWTError:
        # Invalid tokens are ignored; they won't be accepted anyway
        pass

def cleanup_blacklist():
    """Remove expired tokens from the blacklist."""
    now = datetime.now(timezone.utc).timestamp()
    expired = [t for t, exp in _blacklist.items() if exp < now]
    for t in expired:
        del _blacklist[t]

def register_user(username: str, password: str) -> int:
    """Create a new user. Returns user id."""
    if not username or not password:
        raise ValueError("Username and password are required")
    if len(username) < 3 or len(username) > 32:
        raise ValueError("Username must be 3-32 characters")
    if len(password) < 8 or len(password) > 128:
        raise ValueError("Password must be 8-128 characters")
    hashed = hash_password(password)
    return create_user(username, hashed)

def authenticate_user(username: str, password: str) -> int:
    """Verify credentials and return user id, or raise ValueError."""
    user = get_user_by_username(username)
    if not user or not verify_password(password, user["password_hash"]):
        raise ValueError("Invalid username or password")
    return user["id"]