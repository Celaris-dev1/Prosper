import threading
import time
import uuid
from typing import Dict, Optional, Tuple, Set

class UserStore:
    def __init__(self):
        self._users: Dict[str, dict] = {}
        self._lock = threading.Lock()

    def create_user(self, username: str, password_hash: str) -> dict:
        with self._lock:
            if username in self._users:
                raise ValueError("Username already exists")
            user = {
                "id": str(uuid.uuid4()),
                "username": username,
                "password_hash": password_hash,
                "created_at": int(time.time())
            }
            self._users[username] = user
            return user

    def get_user_by_username(self, username: str) -> Optional[dict]:
        with self._lock:
            return self._users.get(username)

    def get_user_by_id(self, user_id: str) -> Optional[dict]:
        with self._lock:
            for user in self._users.values():
                if user["id"] == user_id:
                    return user
            return None

class TokenBlacklist:
    def __init__(self):
        self._revoked: Set[Tuple[str, int]] = set()  # (jti, expires_at)
        self._lock = threading.Lock()

    def revoke(self, jti: str, expires_at: int):
        with self._lock:
            self._revoked.add((jti, expires_at))

    def is_revoked(self, jti: str) -> bool:
        now = int(time.time())
        with self._lock:
            # Clean expired entries
            self._revoked = {(j, e) for j, e in self._revoked if e > now}
            return any(j == jti for j, e in self._revoked)