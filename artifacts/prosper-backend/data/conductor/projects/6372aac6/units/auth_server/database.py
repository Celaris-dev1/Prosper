import sqlite3
import threading
from contextlib import contextmanager
from typing import Optional, Dict, Any

DB_PATH = "auth.db"
_db_lock = threading.Lock()

def init_db() -> None:
    """Create the users table if it doesn't exist."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()

@contextmanager
def get_connection():
    """Yield a thread-safe SQLite connection."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        with _db_lock:
            yield conn
            conn.commit()
    finally:
        conn.close()

def create_user(username: str, password_hash: str) -> Dict[str, Any]:
    """Insert a new user and return the user dict."""
    with get_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, password_hash)
        )
        user_id = cursor.lastrowid
    return {"id": user_id, "username": username}

def get_user_by_username(username: str) -> Optional[Dict[str, Any]]:
    """Fetch a user by username, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,)
        ).fetchone()
    if row:
        return dict(row)
    return None

def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a user by ID, or None if not found."""
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()
    if row:
        return dict(row)
    return None