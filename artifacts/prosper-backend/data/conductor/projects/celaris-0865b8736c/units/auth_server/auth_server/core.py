import bcrypt
import uuid
from datetime import datetime, timezone
from typing import Dict, Optional, Set

class User:
    def __init__(self, username: str, email: str, password: str):
        self.id = str(uuid.uuid4())
        self.username = username
        self.email = email
        self.password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        self.created_at = datetime.now(timezone.utc)

    def verify_password(self, password: str) -> bool:
        return bcrypt.checkpw(password.encode('utf-8'), self.password_hash.encode('utf-8'))

class TokenBlacklist:
    def __init__(self):
        self._blacklist: Set[str] = set()

    def add(self, jti: str):
        self._blacklist.add(jti)

    def is_blacklisted(self, jti: str) -> bool:
        return jti in self._blacklist

# In-memory stores
user_store: Dict[str, User] = {}  # username -> User
blacklist = TokenBlacklist()

def create_user(username: str, email: str, password: str) -> User:
    if username in user_store:
        raise ValueError("Username already exists")
    user = User(username, email, password)
    user_store[username] = user
    return user

def get_user_by_username(username: str) -> Optional[User]:
    return user_store.get(username)

def get_user_by_email(email: str) -> Optional[User]:
    for user in user_store.values():
        if user.email == email:
            return user
    return None