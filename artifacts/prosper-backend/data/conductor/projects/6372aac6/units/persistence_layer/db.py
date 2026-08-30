"""
Celaris persistence layer using SQLite.

Provides a Database class with CRUD helpers for players, sessions, inventory,
and world_state tables. Enables WAL mode and foreign key constraints.
"""

import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Union


class Database:
    """SQLite database wrapper for Celaris persistence."""

    def __init__(self, db_path: str = ":memory:"):
        """
        Initialize the database connection.

        Args:
            db_path: Path to SQLite database file, or ':memory:' for in-memory.
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._configure()
        self.initialize_schema()

    def _configure(self) -> None:
        """Set PRAGMA options for WAL mode, foreign keys, and busy timeout."""
        with self.conn:
            self.conn.execute("PRAGMA foreign_keys = ON;")
            self.conn.execute("PRAGMA journal_mode = WAL;")
            self.conn.execute("PRAGMA busy_timeout = 5000;")

    def initialize_schema(self) -> None:
        """Create tables if they do not exist."""
        with self.conn:
            self.conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS players (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    player_id INTEGER NOT NULL,
                    token TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP NOT NULL,
                    FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id INTEGER NOT NULL,
                    item_type TEXT NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 0,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE,
                    UNIQUE(player_id, item_type)
                );

                CREATE TABLE IF NOT EXISTS world_state (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_player_id ON sessions(player_id);
                CREATE INDEX IF NOT EXISTS idx_inventory_player_id ON inventory(player_id);
                """
            )

    @contextmanager
    def transaction(self):
        """Context manager for atomic transactions."""
        try:
            yield self.conn
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def execute(self, query: str, params: tuple = ()) -> sqlite3.Cursor:
        """Execute a single SQL statement with parameters."""
        return self.conn.execute(query, params)

    def query(self, query: str, params: tuple = ()) -> List[sqlite3.Row]:
        """Execute a SELECT and return all rows."""
        cursor = self.conn.execute(query, params)
        return cursor.fetchall()

    def query_one(self, query: str, params: tuple = ()) -> Optional[sqlite3.Row]:
        """Execute a SELECT and return one row or None."""
        cursor = self.conn.execute(query, params)
        return cursor.fetchone()

    # ---------- Players ----------
    def create_player(self, username: str) -> int:
        """Insert a new player and return the new ID."""
        if not isinstance(username, str) or not username.strip():
            raise ValueError("username must be a non-empty string")
        with self.transaction():
            cursor = self.execute(
                "INSERT INTO players (username) VALUES (?)", (username.strip(),)
            )
            return cursor.lastrowid

    def get_player(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a player by ID."""
        row = self.query_one("SELECT * FROM players WHERE id = ?", (player_id,))
        return dict(row) if row else None

    def get_player_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by username."""
        row = self.query_one("SELECT * FROM players WHERE username = ?", (username,))
        return dict(row) if row else None

    def update_player(self, player_id: int, username: Optional[str] = None) -> bool:
        """Update a player's username. Returns True if a row was updated."""
        if username is not None:
            if not isinstance(username, str) or not username.strip():
                raise ValueError("username must be a non-empty string")
            with self.transaction():
                cursor = self.execute(
                    "UPDATE players SET username = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (username.strip(), player_id),
                )
                return cursor.rowcount > 0
        return False

    def delete_player(self, player_id: int) -> bool:
        """Delete a player by ID. Returns True if a row was deleted."""
        with self.transaction():
            cursor = self.execute("DELETE FROM players WHERE id = ?", (player_id,))
            return cursor.rowcount > 0

    # ---------- Sessions ----------
    def create_session(
        self, session_id: str, player_id: int, token: str, expires_at: str
    ) -> None:
        """Insert a new session."""
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("session_id must be a non-empty string")
        if not isinstance(player_id, int):
            raise ValueError("player_id must be an integer")
        if not isinstance(token, str) or not token:
            raise ValueError("token must be a non-empty string")
        if not isinstance(expires_at, str) or not expires_at:
            raise ValueError("expires_at must be a non-empty string")
        with self.transaction():
            self.execute(
                "INSERT INTO sessions (id, player_id, token, expires_at) VALUES (?, ?, ?, ?)",
                (session_id, player_id, token, expires_at),
            )

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a session by ID."""
        row = self.query_one("SELECT * FROM sessions WHERE id = ?", (session_id,))
        return dict(row) if row else None

    def get_sessions_by_player(self, player_id: int) -> List[Dict[str, Any]]:
        """Fetch all sessions for a player."""
        rows = self.query("SELECT * FROM sessions WHERE player_id = ?", (player_id,))
        return [dict(row) for row in rows]

    def update_session_token(self, session_id: str, new_token: str) -> bool:
        """Update a session's token. Returns True if updated."""
        if not isinstance(new_token, str) or not new_token:
            raise ValueError("new_token must be a non-empty string")
        with self.transaction():
            cursor = self.execute(
                "UPDATE sessions SET token = ? WHERE id = ?", (new_token, session_id)
            )
            return cursor.rowcount > 0

    def delete_session(self, session_id: str) -> bool:
        """Delete a session by ID. Returns True if deleted."""
        with self.transaction():
            cursor = self.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            return cursor.rowcount > 0

    def delete_expired_sessions(self) -> int:
        """Delete sessions that have expired. Returns number of deleted rows."""
        with self.transaction():
            cursor = self.execute(
                "DELETE FROM sessions WHERE expires_at < CURRENT_TIMESTAMP"
            )
            return cursor.rowcount

    # ---------- Inventory ----------
    def create_inventory_item(
        self, player_id: int, item_type: str, quantity: int = 0
    ) -> int:
        """Insert a new inventory item. Returns the new ID."""
        if not isinstance(player_id, int):
            raise ValueError("player_id must be an integer")
        if not isinstance(item_type, str) or not item_type.strip():
            raise ValueError("item_type must be a non-empty string")
        if not isinstance(quantity, int) or quantity < 0:
            raise ValueError("quantity must be a non-negative integer")
        with self.transaction():
            cursor = self.execute(
                "INSERT INTO inventory (player_id, item_type, quantity) VALUES (?, ?, ?)",
                (player_id, item_type.strip(), quantity),
            )
            return cursor.lastrowid

    def get_inventory(self, player_id: int) -> List[Dict[str, Any]]:
        """Fetch all inventory items for a player."""
        rows = self.query(
            "SELECT * FROM inventory WHERE player_id = ?", (player_id,)
        )
        return [dict(row) for row in rows]

    def get_inventory_item(
        self, player_id: int, item_type: str
    ) -> Optional[Dict[str, Any]]:
        """Fetch a specific inventory item for a player."""
        row = self.query_one(
            "SELECT * FROM inventory WHERE player_id = ? AND item_type = ?",
            (player_id, item_type),
        )
        return dict(row) if row else None

    def update_inventory_quantity(
        self, player_id: int, item_type: str, new_quantity: int
    ) -> bool:
        """Update the quantity of an inventory item. Returns True if updated."""
        if not isinstance(new_quantity, int) or new_quantity < 0:
            raise ValueError("new_quantity must be a non-negative integer")
        with self.transaction():
            cursor = self.execute(
                "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE player_id = ? AND item_type = ?",
                (new_quantity, player_id, item_type),
            )
            return cursor.rowcount > 0

    def delete_inventory_item(self, player_id: int, item_type: str) -> bool:
        """Delete an inventory item. Returns True if deleted."""
        with self.transaction():
            cursor = self.execute(
                "DELETE FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type),
            )
            return cursor.rowcount > 0

    # ---------- World State ----------
    def set_world_state(self, key: str, value: str) -> None:
        """Upsert a world state key-value pair."""
        if not isinstance(key, str) or not key.strip():
            raise ValueError("key must be a non-empty string")
        if not isinstance(value, str):
            raise ValueError("value must be a string")
        with self.transaction():
            self.execute(
                "INSERT INTO world_state (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value, "
                "updated_at = CURRENT_TIMESTAMP",
                (key.strip(), value),
            )

    def get_world_state(self, key: str) -> Optional[str]:
        """Fetch a world state value by key."""
        row = self.query_one("SELECT value FROM world_state WHERE key = ?", (key,))
        return row["value"] if row else None

    def delete_world_state(self, key: str) -> bool:
        """Delete a world state key. Returns True if deleted."""
        with self.transaction():
            cursor = self.execute("DELETE FROM world_state WHERE key = ?", (key,))
            return cursor.rowcount > 0

    def close(self) -> None:
        """Close the database connection."""
        self.conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()