import bcrypt
import jwt
import uuid
from datetime import datetime, timedelta, timezone
from config import Config

# In-memory blacklist for token jti (production: use Redis/DB)
_blacklist = set()

def hash_password(password: str) -> str:
    """Hash a plaintext password with bcrypt."""
    salt = bcrypt.gensalt(rounds=Config.BCRYPT_ROUNDS)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False

def _create_token(user_id: int, token_type: str, expiry_seconds: int) -> str:
    """Create a JWT with a unique jti."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": token_type,
        "jti": str(uuid.uuid4()),
        "iat": now,
        "exp": now + timedelta(seconds=expiry_seconds)
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def create_access_token(user_id: int) -> str:
    return _create_token(user_id, "access", Config.ACCESS_TOKEN_EXPIRY)

def create_refresh_token(user_id: int) -> str:
    return _create_token(user_id, "refresh", Config.REFRESH_TOKEN_EXPIRY)

def decode_token(token: str) -> dict:
    """Decode and validate a JWT. Raises jwt.PyJWTError on failure."""
    return jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])

def blacklist_token(token: str) -> None:
    """Add a token's jti to the blacklist."""
    try:
        payload = decode_token(token)
        _blacklist.add(payload["jti"])
    except jwt.PyJWTError:
        # Invalid token, nothing to blacklist
        pass

def is_token_blacklisted(token: str) -> bool:
    """Check if a token's jti is blacklisted."""
    try:
        payload = decode_token(token)
        return payload["jti"] in _blacklist
    except jwt.PyJWTError:
        return False