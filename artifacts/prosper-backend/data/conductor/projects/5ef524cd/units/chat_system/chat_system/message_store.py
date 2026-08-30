"""
SQLite-backed message store for chat history.
Uses parameterized queries to prevent SQL injection.
"""
import sqlite3
import threading
from typing import List, Dict, Any

class MessageStore:
    def __init__(self, db_path: str = ":memory:"):
        self._db_path = db_path
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self):
        with self._lock:
            conn = sqlite3.connect(self._db_path)
            try:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS messages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        channel_type TEXT NOT NULL,
                        channel_id TEXT NOT NULL,
                        sender_id TEXT NOT NULL,
                        sender_name TEXT NOT NULL,
                        text TEXT NOT NULL,
                        timestamp REAL NOT NULL
                    )
                """)
                conn.commit()
            finally:
                conn.close()

    def add_message(self, channel_type: str, channel_id: str,
                    sender_id: str, sender_name: str, text: str) -> None:
        """Insert a new message."""
        with self._lock:
            conn = sqlite3.connect(self._db_path)
            try:
                conn.execute(
                    "INSERT INTO messages (channel_type, channel_id, sender_id, sender_name, text, timestamp) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (channel_type, channel_id, sender_id, sender_name, text, time.time())
                )
                conn.commit()
            finally:
                conn.close()

    def get_recent(self, channel_type: str, channel_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Retrieve most recent messages for a channel."""
        with self._lock:
            conn = sqlite3.connect(self._db_path)
            try:
                cursor = conn.execute(
                    "SELECT sender_id, sender_name, text, timestamp FROM messages "
                    "WHERE channel_type = ? AND channel_id = ? "
                    "ORDER BY timestamp DESC LIMIT ?",
                    (channel_type, channel_id, limit)
                )
                rows = cursor.fetchall()
                # Reverse to chronological order
                rows.reverse()
                return [
                    {
                        "sender_id": r[0],
                        "sender_name": r[1],
                        "text": r[2],
                        "timestamp": r[3]
                    }
                    for r in rows
                ]
            finally:
                conn.close()

# Usage example:
# store = MessageStore("chat.db")
# store.add_message("global", "all", "p1", "Player1", "Hello")
# history = store.get_recent("global", "all", 10)