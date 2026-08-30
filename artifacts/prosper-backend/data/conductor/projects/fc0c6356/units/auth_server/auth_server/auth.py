import bcrypt
import jwt
import uuid
from datetime import datetime, timedelta, timezone
from .config import Config
from .db import Database

class AuthError(Exception):
    pass

class Auth:
    def __init__(self, db: Database):
        self.db = db

    def hash_password(self, password: str) -> str:
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

    def verify_password(self, password: str, password_hash: str) -> bool:
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))

    def _create_token(self, user_id: int, username: str, token_type: str, expires_delta: timedelta) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            'sub': str(user_id),
            'username': username,
            'type': token_type,
            'iat': now,
            'exp': now + expires_delta,
            'jti': str(uuid.uuid4())
        }
        return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.ALGORITHM)

    def create_access_token(self, user_id: int, username: str) -> str:
        return self._create_token(user_id, username, 'access', timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES))

    def create_refresh_token(self, user_id: int, username: str) -> str:
        return self._create_token(user_id, username, 'refresh', timedelta(days=Config.REFRESH_TOKEN_EXPIRE_DAYS))

    def decode_token(self, token: str, expected_type: str) -> dict:
        try:
            payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.ALGORITHM])
        except jwt.ExpiredSignatureError:
            raise AuthError('Token expired')
        except jwt.InvalidTokenError:
            raise AuthError('Invalid token')
        if payload.get('type') != expected_type:
            raise AuthError('Invalid token type')
        if self.db.is_token_blacklisted(payload['jti']):
            raise AuthError('Token has been revoked')
        return payload

    def blacklist_token(self, token: str) -> None:
        try:
            payload = jwt.decode(token, Config.SECRET_KEY, algorithms=[Config.ALGORITHM])
        except jwt.InvalidTokenError:
            raise AuthError('Invalid token')
        self.db.add_token_to_blacklist(payload['jti'], datetime.fromtimestamp(payload['exp'], tz=timezone.utc))