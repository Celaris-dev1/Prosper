import time
import threading
from typing import Dict, Optional

class Database:
    def __init__(self):
        self._users: Dict[str, Dict] = {}
        self._blacklist: Dict[str, float] = {}  # jti -> expiry timestamp
        self._lock = threading.Lock()

    def add_user(self, username: str, password_hash: str) -> bool:
        with self._lock:
            if username in self._users:
                return False
            self._users[username] = {
                "password_hash": password_hash,
                "created_at": time.time()
            }
            return True

    def get_user(self, username: str) -> Optional[Dict]:
        with self._lock:
            return self._users.get(username)

    def blacklist_token(self, jti: str, expires_at: float) -> None:
        with self._lock:
            self._blacklist[jti] = expires_at

    def is_blacklisted(self, jti: str) -> bool:
        with self._lock:
            if jti in self._blacklist:
                if self._blacklist[jti] > time.time():
                    return True
                else:
                    del self._blacklist[jti]
            return False

    def cleanup_blacklist(self) -> None:
        with self._lock:
            now = time.time()
            expired = [jti for jti, exp in self._blacklist.items() if exp <= now]
            for jti in expired:
                del self._blacklist[jti]

db = Database()