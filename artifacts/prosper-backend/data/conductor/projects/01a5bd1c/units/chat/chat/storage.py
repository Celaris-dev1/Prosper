"""In-memory storage for the chat service."""
from typing import Dict, List, Optional
from .models import User, Channel, Message, Token
import time
import hashlib
import secrets
import threading


class ChatStorage:
    """Thread-safe in-memory storage for users, channels, messages, and tokens."""

    def __init__(self):
        self._lock = threading.RLock()
        self._users: Dict[str, User] = {}
        self._channels: Dict[str, Channel] = {}
        self._tokens: Dict[str, Token] = {}
        self._message_counter = 0
        self._channel_counter = 0
        # Create a default admin user
        self._create_default_user()

    def _create_default_user(self):
        """Create a default admin user for testing."""
        username = "admin"
        password = "admin123"
        salt = secrets.token_hex(16)
        password_hash = self._hash_password(password, salt)
        user = User(username=username, password_hash=password_hash, salt=salt)
        self._users[username] = user

    def _hash_password(self, password: str, salt: str) -> str:
        """Hash a password with a salt using SHA-256."""
        return hashlib.sha256((salt + password).encode()).hexdigest()

    def register_user(self, username: str, password: str) -> bool:
        """Register a new user. Returns True if successful, False if username exists."""
        with self._lock:
            if username in self._users:
                return False
            if not username or not password:
                return False
            salt = secrets.token_hex(16)
            password_hash = self._hash_password(password, salt)
            self._users[username] = User(username=username, password_hash=password_hash, salt=salt)
            return True

    def authenticate(self, username: str, password: str) -> Optional[str]:
        """Authenticate a user and return a token, or None on failure."""
        with self._lock:
            user = self._users.get(username)
            if not user:
                return None
            if user.password_hash != self._hash_password(password, user.salt):
                return None
            token = secrets.token_urlsafe(32)
            expires_at = time.time() + 3600  # 1 hour
            self._tokens[token] = Token(token=token, username=username, expires_at=expires_at)
            return token

    def validate_token(self, token: str) -> Optional[str]:
        """Validate a token and return the username, or None if invalid/expired."""
        with self._lock:
            token_obj = self._tokens.get(token)
            if not token_obj:
                return None
            if token_obj.expires_at < time.time():
                del self._tokens[token]
                return None
            return token_obj.username

    def create_channel(self, name: str, creator: str) -> str:
        """Create a new channel and return its ID."""
        with self._lock:
            self._channel_counter += 1
            channel_id = f"ch_{self._channel_counter}"
            channel = Channel(channel_id=channel_id, name=name, created_by=creator)
            self._channels[channel_id] = channel
            return channel_id

    def list_channels(self) -> List[Dict]:
        """Return a list of channel metadata."""
        with self._lock:
            return [
                {
                    "channel_id": ch.channel_id,
                    "name": ch.name,
                    "created_by": ch.created_by,
                    "created_at": ch.created_at,
                }
                for ch in self._channels.values()
            ]

    def get_channel(self, channel_id: str) -> Optional[Channel]:
        """Get a channel by ID."""
        with self._lock:
            return self._channels.get(channel_id)

    def add_message(self, channel_id: str, sender: str, content: str) -> Optional[str]:
        """Add a message to a channel. Returns message ID or None if channel not found."""
        with self._lock:
            channel = self._channels.get(channel_id)
            if not channel:
                return None
            self._message_counter += 1
            message_id = f"msg_{self._message_counter}"
            message = Message(
                message_id=message_id,
                channel_id=channel_id,
                sender=sender,
                content=content,
            )
            channel.messages.append(message)
            return message_id

    def get_messages(self, channel_id: str, after: float = 0.0) -> List[Dict]:
        """Get messages in a channel after a given timestamp."""
        with self._lock:
            channel = self._channels.get(channel_id)
            if not channel:
                return []
            return [
                {
                    "message_id": m.message_id,
                    "channel_id": m.channel_id,
                    "sender": m.sender,
                    "content": m.content,
                    "timestamp": m.timestamp,
                }
                for m in channel.messages
                if m.timestamp > after
            ]