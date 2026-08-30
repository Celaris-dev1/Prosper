import sqlite3
import os
import json
from typing import Any, Dict, List, Optional
from datetime import datetime, timezone

class PersistenceLayer:
    """
    SQLite persistence layer for Coop Arena Shooter.
    Handles players, sessions, inventory, and world state.
    Uses WAL mode and parameterized queries for security.
    """

    def __init__(self, db_path: str = "game.db"):
        """
        Initialize the persistence layer.

        :param db_path: Path to the SQLite database file.
        """
        self.db_path = db_path
        self._initialize_db()

    def _connect(self) -> sqlite3.Connection:
        """Create a new database connection with WAL mode enabled."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        return conn

    def _initialize_db(self) -> None:
        """Create tables if they don't exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            token TEXT NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_id INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
            item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(player_id, item_id)
        );

        CREATE TABLE IF NOT EXISTS world_state (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        conn = self._connect()
        try:
            conn.executescript(schema)
            conn.commit()
        finally:
            conn.close()

    # --------------------- Player CRUD ---------------------
    def create_player(self, username: str, password_hash: str) -> int:
        """
        Insert a new player.

        :param username: Unique username.
        :param password_hash: Bcrypt hash of the password.
        :return: The new player's ID.
        :raises ValueError: If username or password_hash is empty.
        :raises sqlite3.IntegrityError: If username already exists.
        """
        if not username or not password_hash:
            raise ValueError("Username and password_hash cannot be empty.")
        conn = self._connect()
        try:
            cur = conn.execute(
                "INSERT INTO players (username, password_hash) VALUES (?, ?)",
                (username, password_hash)
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_player(self, player_id: int) -> Optional[Dict[str, Any]]:
        """Fetch a player by ID."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM players WHERE id = ?", (player_id,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def get_player_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Fetch a player by username."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM players WHERE username = ?", (username,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_player(self, player_id: int, **fields: Any) -> bool:
        """
        Update player fields (e.g., password_hash, last_login).
        Only whitelisted columns are allowed.
        """
        allowed = {"password_hash", "last_login"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values())
        values.append(player_id)
        conn = self._connect()
        try:
            cur = conn.execute(
                f"UPDATE players SET {set_clause} WHERE id = ?", values
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def delete_player(self, player_id: int) -> bool:
        """Delete a player and all related data (cascade)."""
        conn = self._connect()
        try:
            cur = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    # --------------------- Session CRUD ---------------------
    def create_session(self, player_id: int, token: str, expires_at: datetime) -> int:
        """
        Insert a new session.

        :param player_id: ID of the player.
        :param token: JWT or session token.
        :param expires_at: Expiration timestamp.
        :return: Session ID.
        """
        if not token or not expires_at:
            raise ValueError("Token and expires_at are required.")
        conn = self._connect()
        try:
            cur = conn.execute(
                "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
                (player_id, token, expires_at.isoformat())
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Fetch a session by token."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT * FROM sessions WHERE token = ?", (token,)
            ).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def delete_session(self, token: str) -> bool:
        """Delete a session (logout)."""
        conn = self._connect()
        try:
            cur = conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def delete_expired_sessions(self) -> int:
        """Delete sessions that have expired."""
        now = datetime.now(timezone.utc).isoformat()
        conn = self._connect()
        try:
            cur = conn.execute(
                "DELETE FROM sessions WHERE expires_at < ?", (now,)
            )
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()

    # --------------------- Inventory CRUD ---------------------
    def add_item_to_inventory(self, player_id: int, item_id: int, quantity: int = 1) -> bool:
        """
        Add or increment quantity of an item in the player's inventory.
        Uses UPSERT to handle existing entries.
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO inventory (player_id, item_id, quantity)
                VALUES (?, ?, ?)
                ON CONFLICT(player_id, item_id) DO UPDATE SET
                    quantity = quantity + excluded.quantity
                """,
                (player_id, item_id, quantity)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def get_inventory(self, player_id: int) -> List[Dict[str, Any]]:
        """Fetch all inventory items for a player."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM inventory WHERE player_id = ?", (player_id,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def update_inventory_quantity(self, player_id: int, item_id: int, new_quantity: int) -> bool:
        """
        Set the quantity of a specific item for a player.
        If new_quantity <= 0, the item is removed.
        """
        conn = self._connect()
        try:
            if new_quantity <= 0:
                cur = conn.execute(
                    "DELETE FROM inventory WHERE player_id = ? AND item_id = ?",
                    (player_id, item_id)
                )
            else:
                cur = conn.execute(
                    "UPDATE inventory SET quantity = ? WHERE player_id = ? AND item_id = ?",
                    (new_quantity, player_id, item_id)
                )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def remove_item_from_inventory(self, player_id: int, item_id: int) -> bool:
        """Remove an item entirely from the player's inventory."""
        conn = self._connect()
        try:
            cur = conn.execute(
                "DELETE FROM inventory WHERE player_id = ? AND item_id = ?",
                (player_id, item_id)
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    # --------------------- World State CRUD ---------------------
    def set_world_state(self, key: str, value: Any) -> bool:
        """
        Store or update a world state entry. Value is JSON-serialized.
        """
        if not key:
            raise ValueError("Key cannot be empty.")
        json_value = json.dumps(value)
        conn = self._connect()
        try:
            conn.execute(
                """
                INSERT INTO world_state (key, value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (key, json_value)
            )
            conn.commit()
            return True
        finally:
            conn.close()

    def get_world_state(self, key: str) -> Optional[Any]:
        """Retrieve a world state entry and deserialize JSON."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT value FROM world_state WHERE key = ?", (key,)
            ).fetchone()
            if row:
                return json.loads(row["value"])
            return None
        finally:
            conn.close()

    def delete_world_state(self, key: str) -> bool:
        """Delete a world state entry."""
        conn = self._connect()
        try:
            cur = conn.execute("DELETE FROM world_state WHERE key = ?", (key,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def close(self) -> None:
        """Close the database (no persistent connection)."""
        pass  # Connections are per-operation; nothing to close.

# Usage example:
# persistence = PersistenceLayer("game.db")
# player_id = persistence.create_player("alice", "$2b$12$...")
# persistence.add_item_to_inventory(player_id, 101, 5)
# inv = persistence.get_inventory(player_id)
# persistence.set_world_state("game_version", "1.0.0")
# version = persistence.get_world_state("game_version")