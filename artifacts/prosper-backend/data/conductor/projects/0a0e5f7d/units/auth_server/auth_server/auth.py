import bcrypt
import jwt
import uuid
from datetime import datetime, timedelta, timezone
from .database import db, BlacklistedToken
from .config import Config

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

def create_access_token(user_id: int, username: str) -> str:
    payload = {
        'sub': str(user_id),
        'username': username,
        'type': 'access',
        'exp': datetime.now(timezone.utc) + timedelta(seconds=Config.JWT_ACCESS_TOKEN_EXPIRES),
        'iat': datetime.now(timezone.utc),
        'jti': str(uuid.uuid4())
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def create_refresh_token(user_id: int, username: str) -> str:
    payload = {
        'sub': str(user_id),
        'username': username,
        'type': 'refresh',
        'exp': datetime.now(timezone.utc) + timedelta(seconds=Config.JWT_REFRESH_TOKEN_EXPIRES),
        'iat': datetime.now(timezone.utc),
        'jti': str(uuid.uuid4())
    }
    return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.JWT_ALGORITHM)

def decode_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise TokenError('Token expired')
    except jwt.InvalidTokenError:
        raise TokenError('Invalid token')

def blacklist_token(jti: str, expires_at: datetime):
    token = BlacklistedToken(jti=jti, expires_at=expires_at)
    db.session.add(token)
    db.session.commit()

def is_token_blacklisted(jti: str) -> bool:
    return BlacklistedToken.query.filter_by(jti=jti).first() is not None

class TokenError(Exception):
    pass