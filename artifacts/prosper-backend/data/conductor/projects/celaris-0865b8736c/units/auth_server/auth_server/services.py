"""
Authentication service: registration, login, token generation, refresh, logout.
"""
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, Tuple

import bcrypt
import jwt

from .models import User, TokenBlacklistEntry

# JWT configuration (read from environment)
JWT_SECRET = os.environ.get("JWT_SECRET", "change-me-in-production")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.environ.get("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


class AuthService:
    """
    Handles user registration, authentication, token lifecycle, and logout.
    Uses in-memory storage for users and token blacklist (for demonstration).
    In production, replace with a persistent database.
    """

    def __init__(self) -> None:
        self._users: Dict[str, User] = {}          # key: user_id
        self._users_by_username: Dict[str, User] = {}
        self._users_by_email: Dict[str, User] = {}
        self._blacklist: Dict[str, TokenBlacklistEntry] = {}  # key: jti

    # ---------- User management ----------
    def register_user(self, username: str, email: str, password: str) -> User:
        """Create a new user. Raises ValueError if username/email already exists."""
        if username in self._users_by_username:
            raise ValueError("Username already taken")
        if email in self._users_by_email:
            raise ValueError("Email already registered")

        user_id = str(uuid.uuid4())
        password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
        user = User(
            id=user_id,
            username=username,
            email=email,
            password_hash=password_hash,
        )
        self._users[user_id] = user
        self._users_by_username[username] = user
        self._users_by_email[email] = user
        return user

    def authenticate_user(self, username_or_email: str, password: str) -> Optional[User]:
        """Verify credentials and return the user, or None if invalid."""
        user = self._find_user(username_or_email)
        if not user:
            return None
        if bcrypt.checkpw(password.encode("utf-8"), user.password_hash.encode("utf-8")):
            return user
        return None

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self._users.get(user_id)

    def _find_user(self, username_or_email: str) -> Optional[User]:
        if username_or_email in self._users_by_username:
            return self._users_by_username[username_or_email]
        if username_or_email in self._users_by_email:
            return self._users_by_email[username_or_email]
        return None

    # ---------- Token generation ----------
    def generate_tokens(self, user: User) -> Tuple[str, str]:
        """Return (access_token, refresh_token)."""
        access_payload = {
            "sub": user.id,
            "username": user.username,
            "type": "access",
            "jti": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES),
            "iat": datetime.now(timezone.utc),
        }
        refresh_payload = {
            "sub": user.id,
            "username": user.username,
            "type": "refresh",
            "jti": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS),
            "iat": datetime.now(timezone.utc),
        }
        access_token = jwt.encode(access_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        refresh_token = jwt.encode(refresh_payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
        return access_token, refresh_token

    def refresh_access_token(self, refresh_token: str) -> Tuple[str, str]:
        """
        Validate a refresh token, blacklist it, and issue a new token pair.
        Returns (new_access_token, new_refresh_token).
        """
        try:
            payload = jwt.decode(refresh_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.PyJWTError:
            raise ValueError("Invalid refresh token")

        if payload.get("type") != "refresh":
            raise ValueError("Token is not a refresh token")

        jti = payload.get("jti")
        if jti in self._blacklist:
            raise ValueError("Refresh token has been revoked")

        user_id = payload.get("sub")
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError("User not found")

        # Blacklist the old refresh token
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        self._blacklist[jti] = TokenBlacklistEntry(
            jti=jti,
            expires_at=expires_at,
            token_type="refresh",
            user_id=user_id,
        )

        # Generate new pair
        return self.generate_tokens(user)

    def revoke_token(self, access_token: str) -> None:
        """Blacklist an access token (logout)."""
        try:
            payload = jwt.decode(access_token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.PyJWTError:
            raise ValueError("Invalid access token")

        if payload.get("type") != "access":
            raise ValueError("Token is not an access token")

        jti = payload.get("jti")
        if jti in self._blacklist:
            return  # already blacklisted

        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        self._blacklist[jti] = TokenBlacklistEntry(
            jti=jti,
            expires_at=expires_at,
            token_type="access",
            user_id=payload.get("sub"),
        )

    def is_token_blacklisted(self, jti: str) -> bool:
        return jti in self._blacklist

    # ---------- Token validation (for protected endpoints) ----------
    def validate_access_token(self, token: str) -> Optional[User]:
        """Return the user if the access token is valid and not blacklisted."""
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.PyJWTError:
            return None
        if payload.get("type") != "access":
            return None
        if self.is_token_blacklisted(payload.get("jti")):
            return None
        return self.get_user_by_id(payload.get("sub"))