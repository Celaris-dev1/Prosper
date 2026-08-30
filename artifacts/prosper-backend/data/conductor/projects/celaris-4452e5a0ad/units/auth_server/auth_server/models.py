"""
Data models for the auth server.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class User:
    """Represents a registered user."""
    id: str
    username: str
    email: str
    password_hash: str
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict:
        """Serialize user to a dictionary (without sensitive data)."""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "created_at": self.created_at.isoformat(),
        }


@dataclass
class TokenBlacklistEntry:
    """Represents a blacklisted JWT token."""
    jti: str
    expires_at: datetime
    token_type: str  # "access" or "refresh"
    user_id: str
    blacklisted_at: datetime = field(default_factory=datetime.utcnow)