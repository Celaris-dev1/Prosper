from flask_bcrypt import Bcrypt
from flask_jwt_extended import create_access_token, create_refresh_token, get_jwt
from models import db, TokenBlacklist

bcrypt = Bcrypt()

def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    return bcrypt.generate_password_hash(password).decode("utf-8")

def verify_password(password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a bcrypt hash."""
    return bcrypt.check_password_hash(password_hash, password)

def generate_tokens(user):
    """Generate access and refresh tokens for a user."""
    access_token = create_access_token(identity=str(user.id), additional_claims={"username": user.username})
    refresh_token = create_refresh_token(identity=str(user.id))
    return access_token, refresh_token

def blacklist_token(jti: str, token_type: str, expires_at) -> None:
    """Add a token's JTI to the blacklist."""
    entry = TokenBlacklist(jti=jti, token_type=token_type, expires_at=expires_at)
    db.session.add(entry)
    db.session.commit()

def is_token_blacklisted(jti: str) -> bool:
    """Check if a JTI is blacklisted."""
    return TokenBlacklist.is_blacklisted(jti)