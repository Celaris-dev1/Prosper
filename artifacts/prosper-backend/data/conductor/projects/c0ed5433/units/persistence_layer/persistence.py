"""
Persistence layer for Coop Arena Shooter v2.
Uses SQLite with WAL mode and parameterized queries for safety.
"""
import sqlite3
import time
from contextlib import contextmanager
from typing import Any, Dict, List, Optional, Union

class PersistenceError(Exception):
    """Custom exception for persistence layer errors."""

class PersistenceLayer:
    """
    Manages SQLite database connection and CRUD operations for players,
    sessions, inventory, and world state.
    """

    def __init__(self, db_path: str = "game.db"):
        self.db_path = db_path
        self._init_connection()

    def _init_connection(self) -> None:
        """Create a connection with WAL mode and foreign keys enabled."""
        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode=WAL;")
        self.connection.execute("PRAGMA foreign_keys=ON;")
        self.init_db()

    @contextmanager
    def _transaction(self):
        """Context manager for automatic commit/rollback."""
        try:
            yield self.connection
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def init_db(self) -> None:
        """Create tables if they don't exist."""
        with self._transaction() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id INTEGER NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    expires_at TIMESTAMP NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS inventory (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id INTEGER NOT NULL,
                    item_id TEXT NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 1,
                    UNIQUE(player_id, item_id),
                    FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS world_state (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE NOT NULL,
                    value TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

    # ── Players ──────────────────────────────────────────────
    def add_player(self, username: str, password_hash: str) -> int:
        """Insert a new player, returns the player ID."""
        if not username or not username.strip():
            raise PersistenceError("Username cannot be empty")
        if len(username) > 50:
            raise PersistenceError("Username too long (max 50 chars)")
        if not password_hash or not password_hash.strip():
            raise PersistenceError("Password hash cannot be empty")
        try:
            with self._transaction() as conn:
                cursor = conn.execute(
                    "INSERT INTO players (username, password_hash) VALUES (?, ?)",
                    (username.strip(), password_hash.strip())
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            raise PersistenceError(f"Username already exists: {username}") from e

    def get_player_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by username."""
        if not username:
            return None
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM players WHERE username = ?",
                (username.strip(),)
            ).fetchone()
            return dict(row) if row else None

    def get_player_by_id(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a player by ID."""
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM players WHERE id = ?",
                (player_id,)
            ).fetchone()
            return dict(row) if row else None

    # ── Sessions ─────────────────────────────────────────────
    def add_session(self, player_id: int, token: str, expires_at: int) -> int:
        """Create a new session for a player. Returns session ID."""
        if not token or not token.strip():
            raise PersistenceError("Token cannot be empty")
        if expires_at <= int(time.time()):
            raise PersistenceError("Expiration must be in the future")
        try:
            with self._transaction() as conn:
                cursor = conn.execute(
                    "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
                    (player_id, token.strip(), expires_at)
                )
                return cursor.lastrowid
        except sqlite3.IntegrityError as e:
            raise PersistenceError("Session token already exists") from e

    def get_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Fetch a session by token, only if not expired."""
        if not token:
            return None
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE token = ? AND expires_at > ?",
                (token.strip(), int(time.time()))
            ).fetchone()
            return dict(row) if row else None

    def delete_session(self, token: str) -> bool:
        """Delete a session (logout). Returns True if deleted."""
        if not token:
            return False
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM sessions WHERE token = ?",
                (token.strip(),)
            )
            return cursor.rowcount > 0

    # ── Inventory ────────────────────────────────────────────
    def add_inventory_item(self, player_id: int, item_id: str, quantity: int = 1) -> None:
        """Add an item to player's inventory. If exists, increment quantity."""
        if quantity <= 0:
            raise PersistenceError("Quantity must be positive")
        if not item_id or not item_id.strip():
            raise PersistenceError("Item ID cannot be empty")
        with self._transaction() as conn:
            # Upsert (increment if exists)
            conn.execute("""
                INSERT INTO inventory (player_id, item_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(player_id, item_id) DO UPDATE SET
                    quantity = quantity + excluded.quantity
            """, (player_id, item_id.strip(), quantity))

    def get_inventory(self, player_id: int) -> List[Dict[str, Any]]:
        """Retrieve all inventory items for a player."""
        with self._transaction() as conn:
            rows = conn.execute(
                "SELECT item_id, quantity FROM inventory WHERE player_id = ?",
                (player_id,)
            ).fetchall()
            return [dict(row) for row in rows]

    def update_inventory_quantity(self, player_id: int, item_id: str, new_quantity: int) -> bool:
        """Set exact quantity for an item. Returns True if updated."""
        if new_quantity < 0:
            raise PersistenceError("Quantity cannot be negative")
        if not item_id or not item_id.strip():
            raise PersistenceError("Item ID cannot be empty")
        with self._transaction() as conn:
            cursor = conn.execute(
                "UPDATE inventory SET quantity = ? WHERE player_id = ? AND item_id = ?",
                (new_quantity, player_id, item_id.strip())
            )
            return cursor.rowcount > 0

    def remove_inventory_item(self, player_id: int, item_id: str) -> bool:
        """Remove an item entirely from inventory. Returns True if removed."""
        if not item_id or not item_id.strip():
            raise PersistenceError("Item ID cannot be empty")
        with self._transaction() as conn:
            cursor = conn.execute(
                "DELETE FROM inventory WHERE player_id = ? AND item_id = ?",
                (player_id, item_id.strip())
            )
            return cursor.rowcount > 0

    # ── World State ──────────────────────────────────────────
    def set_world_state(self, key: str, value: str) -> None:
        """Set or update a world state key-value pair."""
        if not key or not key.strip():
            raise PersistenceError("Key cannot be empty")
        if value is None:
            value = ""
        with self._transaction() as conn:
            conn.execute("""
                INSERT INTO world_state (key, value)
                VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
            """, (key.strip(), value))

    def get_world_state(self, key: str) -> Optional[str]:
        """Get a world state value by key."""
        if not key:
            return None
        with self._transaction() as conn:
            row = conn.execute(
                "SELECT value FROM world_state WHERE key = ?",
                (key.strip(),)
            ).fetchone()
            return row["value"] if row else None

    # ── Cleanup ──────────────────────────────────────────────
    def close(self) -> None:
        """Close the database connection."""
        if self.connection:
            self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

# Usage example:
# with PersistenceLayer("game.db") as db:
#     player_id = db.add_player("player1", "hashed_password")
#     db.add_session(player_id, "token123", int(time.time()) + 3600)
#     session = db.get_session("token123")
#     db.add_inventory_item(player_id, "weapon_rifle", 1)
#     inv = db.get_inventory(player_id)
#     db.set_world_state("current_round", "5")
#     round_num = db.get_world_state("current_round")