"""
SQLite persistence layer for Sky Colony Defense.

Provides a Database class that manages the connection, initializes the schema,
and exposes CRUD helpers for players, sessions, inventory, and world state.
All queries use parameterized statements to prevent SQL injection.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# Default schema file location relative to this module.
_SCHEMA_PATH = Path(__file__).parent / "schema.sql"


class Database:
    """
    Manages a SQLite database connection and provides high-level CRUD methods.

    The connection is opened in WAL mode for better concurrency. The schema is
    applied automatically on initialization if the database file is new or
    missing tables.
    """

    def __init__(self, db_path: Union[str, Path] = ":memory:"):
        """
        Initialize the database connection and apply the schema.

        Args:
            db_path: Path to the SQLite database file. Use ":memory:" for an
                in-memory database (useful for tests).
        """
        self.db_path = str(db_path)
        self._conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._apply_schema()

    def _apply_schema(self) -> None:
        """Execute the schema SQL from schema.sql."""
        schema_sql = _SCHEMA_PATH.read_text(encoding="utf-8")
        with self._conn:
            self._conn.executescript(schema_sql)

    @contextmanager
    def _transaction(self):
        """Context manager for a transaction with automatic commit/rollback."""
        try:
            yield self._conn
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    # ------------------------------------------------------------------
    # Players
    # ------------------------------------------------------------------
    def create_player(self, username: str) -> int:
        """
        Create a new player.

        Args:
            username: Unique player username.

        Returns:
            The new player's ID.

        Raises:
            ValueError: If username is empty or not a string.
            sqlite3.IntegrityError: If username already exists.
        """
        if not isinstance(username, str) or not username.strip():
            raise ValueError("username must be a non-empty string")
        with self._transaction() as conn:
            cursor = conn.execute(
                "INSERT INTO players (username) VALUES (?)",
                (username.strip(),),
            )
            return cursor.lastrowid

    def get_player(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a player by ID. Returns None if not found."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM players WHERE id = ?", (player_id,)
            ).fetchone()
            return dict(row) if row else None

    def get_player_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by username. Returns None if not found."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM players WHERE username = ?", (username,)
            ).fetchone()
            return dict(row) if row else None

    def update_player(self, player_id: int, **fields: Any) -> bool:
        """
        Update player fields (e.g., last_seen).

        Args:
            player_id: ID of the player to update.
            **fields: Columns to update. Allowed: username, last_seen.

        Returns:
            True if a row was updated, False otherwise.
        """
        allowed = {"username", "last_seen"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{col} = ?" for col in updates)
        values = list(updates.values()) + [player_id]
        with self._transaction() as conn:
            cursor = conn.execute(
                f"UPDATE players SET {set_clause} WHERE id = ?", values
            )
            return cursor.rowcount > 0

    def delete_player(self, player_id: int) -> bool:
        """Delete a player and all related data (cascade)."""
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM players WHERE id = ?", (player_id,)
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # Sessions
    # ------------------------------------------------------------------
    def create_session(
        self,
        session_id: str,
        player_id: int,
        token: str,
        expires_at: str,
    ) -> None:
        """
        Create a new session.

        Args:
            session_id: Unique session identifier (e.g., UUID).
            player_id: ID of the player.
            token: Authentication token.
            expires_at: ISO timestamp when the session expires.

        Raises:
            ValueError: If any argument is invalid.
            sqlite3.IntegrityError: If session_id already exists or player_id
                does not reference a valid player.
        """
        if not session_id or not token or not expires_at:
            raise ValueError("session_id, token, and expires_at are required")
        with self._transaction() as conn:
            conn.execute(
                "INSERT INTO sessions (id, player_id, token, expires_at) "
                "VALUES (?, ?, ?, ?)",
                (session_id, player_id, token, expires_at),
            )

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a session by ID. Returns None if not found."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            return dict(row) if row else None

    def delete_session(self, session_id: str) -> bool:
        """Delete a session by ID."""
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE id = ?", (session_id,)
            )
            return cursor.rowcount > 0

    def delete_expired_sessions(self, now: str) -> int:
        """Delete all sessions that have expired before `now`."""
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE expires_at < ?", (now,)
            )
            return cursor.rowcount

    # ------------------------------------------------------------------
    # Inventory
    # ------------------------------------------------------------------
    def add_inventory_item(
        self, player_id: int, item_type: str, quantity: int = 1
    ) -> None:
        """
        Add a quantity of an item to a player's inventory.

        If the item already exists, the quantity is incremented.

        Args:
            player_id: ID of the player.
            item_type: Type of item (e.g., 'wood', 'crystal').
            quantity: Amount to add (must be positive).

        Raises:
            ValueError: If quantity is not positive or item_type is empty.
            sqlite3.IntegrityError: If player_id does not exist.
        """
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        if not item_type:
            raise ValueError("item_type must be non-empty")
        with self._transaction() as conn:
            conn.execute(
                """
                INSERT INTO inventory (player_id, item_type, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(player_id, item_type)
                DO UPDATE SET quantity = quantity + excluded.quantity,
                              updated_at = CURRENT_TIMESTAMP
                """,
                (player_id, item_type, quantity),
            )

    def get_inventory(self, player_id: int) -> List[Dict[str, Any]]:
        """Fetch all inventory items for a player."""
        with self._transaction() as conn:
            rows = conn.execute(
                "SELECT item_type, quantity FROM inventory WHERE player_id = ?",
                (player_id,),
            ).fetchall()
            return [dict(row) for row in rows]

    def get_inventory_item(
        self, player_id: int, item_type: str
    ) -> Optional[Dict[str, Any]]:
        """Fetch a specific inventory item for a player."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type),
            ).fetchone()
            return dict(row) if row else None

    def update_inventory_item(
        self, player_id: int, item_type: str, quantity: int
    ) -> bool:
        """
        Set the exact quantity of an inventory item.

        Args:
            player_id: ID of the player.
            item_type: Type of item.
            quantity: New quantity (must be >= 0).

        Returns:
            True if the item existed and was updated, False otherwise.
        """
        if quantity < 0:
            raise ValueError("quantity cannot be negative")
        with self._transaction() as conn:
            cursor = conn.execute(
                "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP "
                "WHERE player_id = ? AND item_type = ?",
                (quantity, player_id, item_type),
            )
            return cursor.rowcount > 0

    def delete_inventory_item(self, player_id: int, item_type: str) -> bool:
        """Remove an inventory item entirely."""
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM inventory WHERE player_id = ? AND item_type = ?",
                (player_id, item_type),
            )
            return cursor.rowcount > 0

    # ------------------------------------------------------------------
    # World State
    # ------------------------------------------------------------------
    def set_world_state(self, key: str, value: str) -> None:
        """
        Set a world state key-value pair.

        If the key exists, its value is updated.

        Args:
            key: Unique state key.
            value: State value (stored as text).
        """
        with self._transaction() as conn:
            conn.execute(
                """
                INSERT INTO world_state (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value,
                                               updated_at = CURRENT_TIMESTAMP
                """,
                (key, value),
            )

    def get_world_state(self, key: str) -> Optional[str]:
        """Fetch a world state value by key. Returns None if not found."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT value FROM world_state WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else None

    def delete_world_state(self, key: str) -> bool:
        """Delete a world state key."""
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM world_state WHERE key = ?", (key,)
            )
            return cursor.rowcount > 0

    def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()