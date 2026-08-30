"""
Persistence Layer for Galaxy Frontier MMO v2.

Uses SQLite with WAL mode to provide CRUD helpers for core tables:
- players
- sessions
- inventory
- world_state

All queries use parameterized statements to prevent SQL injection.
DB path is read from environment variable (default: 'galaxy.db').
"""
import os
import sqlite3
from contextlib import contextmanager
from typing import Optional, Dict, Any, List, Union

DB_PATH_ENV = "GALAXY_DB_PATH"
DEFAULT_DB_PATH = "galaxy.db"

class PersistenceError(Exception):
    """Custom exception for persistence layer errors."""

class Database:
    """
    Manages SQLite connection and provides thread-safe CRUD operations.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or os.getenv(DB_PATH_ENV, DEFAULT_DB_PATH)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        """Create a new connection with WAL mode enabled."""
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    @contextmanager
    def _cursor(self):
        """Context manager for a cursor that commits/rollbacks on exit."""
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            yield cur
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise PersistenceError(f"Database operation failed: {e}") from e
        finally:
            conn.close()

    def _init_db(self):
        """Create tables if they don't exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            player_id INTEGER NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER NOT NULL,
            item_type TEXT NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            metadata TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE,
            UNIQUE(player_id, item_type)
        );

        CREATE TABLE IF NOT EXISTS world_state (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        with self._cursor() as cur:
            cur.executescript(schema)

    # ---------- PLAYERS ----------
    def create_player(self, username: str, email: str, password_hash: str) -> int:
        """Insert a new player and return the ID."""
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO players (username, email, password_hash) VALUES (?, ?, ?)",
                (username, email, password_hash)
            )
            return cur.lastrowid

    def get_player(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a player by ID."""
        with self._cursor() as cur:
            cur.execute("SELECT * FROM players WHERE id = ?", (player_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_player_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by username."""
        with self._cursor() as cur:
            cur.execute("SELECT * FROM players WHERE username = ?", (username,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_player_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by email."""
        with self._cursor() as cur:
            cur.execute("SELECT * FROM players WHERE email = ?", (email,))
            row = cur.fetchone()
            return dict(row) if row else None

    def update_player(self, player_id: int, **fields) -> bool:
        """
        Update player fields. Allowed fields: username, email, password_hash, last_login.
        Returns True if updated, False if player not found.
        """
        allowed = {"username", "email", "password_hash", "last_login"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [player_id]
        with self._cursor() as cur:
            cur.execute(f"UPDATE players SET {set_clause} WHERE id = ?", values)
            return cur.rowcount > 0

    def delete_player(self, player_id: int) -> bool:
        """Delete a player and cascade to related records."""
        with self._cursor() as cur:
            cur.execute("DELETE FROM players WHERE id = ?", (player_id,))
            return cur.rowcount > 0

    # ---------- SESSIONS ----------
    def create_session(self, token: str, player_id: int, expires_at: str) -> bool:
        """Insert a new session token."""
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO sessions (token, player_id, expires_at) VALUES (?, ?, ?)",
                (token, player_id, expires_at)
            )
            return True

    def get_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Fetch a session by token."""
        with self._cursor() as cur:
            cur.execute("SELECT * FROM sessions WHERE token = ?", (token,))
            row = cur.fetchone()
            return dict(row) if row else None

    def delete_session(self, token: str) -> bool:
        """Delete a session (logout)."""
        with self._cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE token = ?", (token,))
            return cur.rowcount > 0

    def delete_expired_sessions(self) -> int:
        """Remove sessions that have expired (expires_at < now)."""
        with self._cursor() as cur:
            cur.execute("DELETE FROM sessions WHERE expires_at < datetime('now')")
            return cur.rowcount

    # ---------- INVENTORY ----------
    def add_item(self, player_id: int, item_type: str, quantity: int = 1, metadata: Optional[str] = None) -> bool:
        """
        Add quantity to an item for a player. If item doesn't exist, create it.
        """
        with self._cursor() as cur:
            # Check if item exists
            cur.execute(
                "SELECT quantity FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type)
            )
            row = cur.fetchone()
            if row:
                new_qty = row["quantity"] + quantity
                cur.execute(
                    "UPDATE inventory SET quantity = ?, metadata = COALESCE(?, metadata), updated_at = CURRENT_TIMESTAMP WHERE player_id = ? AND item_type = ?",
                    (new_qty, metadata, player_id, item_type)
                )
            else:
                cur.execute(
                    "INSERT INTO inventory (player_id, item_type, quantity, metadata) VALUES (?, ?, ?, ?)",
                    (player_id, item_type, quantity, metadata)
                )
            return True

    def remove_item(self, player_id: int, item_type: str, quantity: int = 1) -> bool:
        """
        Remove quantity from an item. Returns False if insufficient quantity.
        """
        with self._cursor() as cur:
            cur.execute(
                "SELECT quantity FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type)
            )
            row = cur.fetchone()
            if not row:
                return False
            current = row["quantity"]
            if current < quantity:
                return False
            new_qty = current - quantity
            if new_qty == 0:
                cur.execute(
                    "DELETE FROM inventory WHERE player_id = ? AND item_type = ?",
                    (player_id, item_type)
                )
            else:
                cur.execute(
                    "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE player_id = ? AND item_type = ?",
                    (new_qty, player_id, item_type)
                )
            return True

    def get_inventory(self, player_id: int) -> List[Dict[str, Any]]:
        """Fetch all items for a player."""
        with self._cursor() as cur:
            cur.execute(
                "SELECT * FROM inventory WHERE player_id = ?",
                (player_id,)
            )
            rows = cur.fetchall()
            return [dict(r) for r in rows]

    def get_item(self, player_id: int, item_type: str) -> Optional[Dict[str, Any]]:
        """Fetch a specific item for a player."""
        with self._cursor() as cur:
            cur.execute(
                "SELECT * FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type)
            )
            row = cur.fetchone()
            return dict(row) if row else None

    # ---------- WORLD STATE ----------
    def set_world_state(self, key: str, value: str) -> bool:
        """Set a key-value pair in world_state (upsert)."""
        with self._cursor() as cur:
            cur.execute(
                "INSERT INTO world_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
                (key, value)
            )
            return True

    def get_world_state(self, key: str) -> Optional[str]:
        """Fetch a value by key."""
        with self._cursor() as cur:
            cur.execute("SELECT value FROM world_state WHERE key = ?", (key,))
            row = cur.fetchone()
            return row["value"] if row else None

    def delete_world_state(self, key: str) -> bool:
        """Delete a world state entry."""
        with self._cursor() as cur:
            cur.execute("DELETE FROM world_state WHERE key = ?", (key,))
            return cur.rowcount > 0

    def get_all_world_state(self) -> Dict[str, str]:
        """Fetch all world state entries as a dict."""
        with self._cursor() as cur:
            cur.execute("SELECT key, value FROM world_state")
            rows = cur.fetchall()
            return {r["key"]: r["value"] for r in rows}

    # ---------- UTILITY ----------
    def health_check(self) -> bool:
        """Verify DB connectivity."""
        try:
            with self._cursor() as cur:
                cur.execute("SELECT 1")
                return True
        except Exception:
            return False

    def close(self):
        """Close any persistent connections (if we kept one)."""
        # This class opens/closes per operation; nothing to close.
        pass

# Example usage
if __name__ == "__main__":
    db = Database()
    db.create_player("alice", "alice@example.com", "hashed_pw")
    pid = db.get_player_by_username("alice")["id"]
    db.add_item(pid, "fuel", 10)
    db.add_item(pid, "ore", 5)
    print(db.get_inventory(pid))
    db.remove_item(pid, "fuel", 3)
    print(db.get_item(pid, "fuel"))
    db.set_world_state("sector", "Alpha")
    print(db.get_world_state("sector"))
    db.delete_player(pid)
    print("Done")