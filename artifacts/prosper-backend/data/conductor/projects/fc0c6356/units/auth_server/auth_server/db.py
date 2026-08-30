import sqlite3
from contextlib import contextmanager
from .config import Config

class Database:
    def __init__(self, db_path=None):
        self.db_path = db_path or Config.DATABASE_PATH
        self._init_db()

    @contextmanager
    def _get_conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self):
        with self._get_conn() as conn:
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

    def create_user(self, username, password_hash):
        with self._get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, password_hash)
                )
                return cur.lastrowid
            except sqlite3.IntegrityError:
                return None

    def get_user_by_username(self, username):
        with self._get_conn() as conn:
            cur = conn.execute(
                "SELECT id, username, password_hash FROM users WHERE username = ?",
                (username,)
            )
            row = cur.fetchone()
            if row:
                return dict(row)
            return None

    def add_token_to_blacklist(self, jti, expires_at):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO token_blacklist (jti, expires_at) VALUES (?, ?)",
                (jti, expires_at)
            )

    def is_token_blacklisted(self, jti):
        with self._get_conn() as conn:
            cur = conn.execute(
                "SELECT 1 FROM token_blacklist WHERE jti = ?",
                (jti,)
            )
            return cur.fetchone() is not None