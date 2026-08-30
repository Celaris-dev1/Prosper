import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from config import settings

@contextmanager
def get_db():
    conn = sqlite3.connect(settings.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_blacklist (
                jti TEXT PRIMARY KEY,
                expires_at TIMESTAMP NOT NULL
            )
        """)

def create_user(username: str, password_hash: str):
    with get_db() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                (username, password_hash)
            )
            return cur.lastrowid
        except sqlite3.IntegrityError:
            return None

def get_user_by_username(username: str):
    with get_db() as conn:
        cur = conn.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cur.fetchone()
        return dict(row) if row else None

def get_user_by_id(user_id: int):
    with get_db() as conn:
        cur = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        return dict(row) if row else None

def add_to_blacklist(jti: str, expires_at: datetime):
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)",
            (jti, expires_at.isoformat())
        )

def is_blacklisted(jti: str) -> bool:
    with get_db() as conn:
        cur = conn.execute("SELECT 1 FROM token_blacklist WHERE jti = ?", (jti,))
        return cur.fetchone() is not None

def cleanup_blacklist():
    with get_db() as conn:
        conn.execute(
            "DELETE FROM token_blacklist WHERE expires_at < ?",
            (datetime.now(timezone.utc).isoformat(),)
        )