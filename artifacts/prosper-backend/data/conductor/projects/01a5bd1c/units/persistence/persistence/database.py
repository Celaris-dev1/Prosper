"""Database access layer using SQLite with parameterized queries."""
import sqlite3
from contextlib import contextmanager
from typing import List, Optional
from datetime import datetime

from .models import Player, World, ChatMessage


class Database:
    """Manages SQLite connection and CRUD operations."""

    def __init__(self, db_path: str = ":memory:"):
        self.db_path = db_path
        self._conn = None
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        """Create a new connection with row factory."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def _get_conn(self):
        """Provide a transactional connection."""
        if self._conn is None:
            self._conn = self._connect()
        conn = self._conn
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise

    def _init_db(self):
        """Create tables if they don't exist."""
        schema = """
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            faction TEXT,
            gold INTEGER NOT NULL DEFAULT 0,
            x REAL NOT NULL DEFAULT 0,
            y REAL NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS worlds (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            max_players INTEGER NOT NULL DEFAULT 100,
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            world_id INTEGER NOT NULL,
            player_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (world_id) REFERENCES worlds(id) ON DELETE CASCADE,
            FOREIGN KEY (player_id) REFERENCES players(id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_chat_world_time ON chat_messages(world_id, timestamp);
        """
        with self._get_conn() as conn:
            conn.executescript(schema)

    # --- Player CRUD ---

    def create_player(self, username: str, password_hash: str, faction: Optional[str] = None) -> Player:
        """Insert a new player. Raises ValueError on duplicate username."""
        if not username or not password_hash:
            raise ValueError("username and password_hash are required")
        with self._get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO players (username, password_hash, faction, created_at) VALUES (?, ?, ?, ?)",
                    (username, password_hash, faction, datetime.utcnow().isoformat())
                )
                player_id = cur.lastrowid
            except sqlite3.IntegrityError:
                raise ValueError(f"Player '{username}' already exists")
        return self.get_player(player_id)

    def get_player(self, player_id: int) -> Optional[Player]:
        """Fetch a player by ID."""
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
        return self._row_to_player(row) if row else None

    def get_player_by_username(self, username: str) -> Optional[Player]:
        """Fetch a player by username."""
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM players WHERE username = ?", (username,)).fetchone()
        return self._row_to_player(row) if row else None

    def update_player(self, player: Player) -> bool:
        """Update an existing player. Returns True if updated."""
        if player.id is None:
            return False
        with self._get_conn() as conn:
            cur = conn.execute(
                """UPDATE players SET
                    username = ?, password_hash = ?, faction = ?, gold = ?, x = ?, y = ?
                   WHERE id = ?""",
                (player.username, player.password_hash, player.faction,
                 player.gold, player.x, player.y, player.id)
            )
            return cur.rowcount > 0

    def delete_player(self, player_id: int) -> bool:
        """Delete a player by ID."""
        with self._get_conn() as conn:
            cur = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
            return cur.rowcount > 0

    # --- World CRUD ---

    def create_world(self, name: str, max_players: int = 100) -> World:
        """Insert a new world. Raises ValueError on duplicate name."""
        if not name or max_players <= 0:
            raise ValueError("name is required and max_players must be positive")
        with self._get_conn() as conn:
            try:
                cur = conn.execute(
                    "INSERT INTO worlds (name, max_players, created_at) VALUES (?, ?, ?)",
                    (name, max_players, datetime.utcnow().isoformat())
                )
                world_id = cur.lastrowid
            except sqlite3.IntegrityError:
                raise ValueError(f"World '{name}' already exists")
        return self.get_world(world_id)

    def get_world(self, world_id: int) -> Optional[World]:
        """Fetch a world by ID."""
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM worlds WHERE id = ?", (world_id,)).fetchone()
        return self._row_to_world(row) if row else None

    def get_world_by_name(self, name: str) -> Optional[World]:
        """Fetch a world by name."""
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM worlds WHERE name = ?", (name,)).fetchone()
        return self._row_to_world(row) if row else None

    def update_world(self, world: World) -> bool:
        """Update an existing world. Returns True if updated."""
        if world.id is None:
            return False
        with self._get_conn() as conn:
            cur = conn.execute(
                "UPDATE worlds SET name = ?, max_players = ? WHERE id = ?",
                (world.name, world.max_players, world.id)
            )
            return cur.rowcount > 0

    def delete_world(self, world_id: int) -> bool:
        """Delete a world by ID."""
        with self._get_conn() as conn:
            cur = conn.execute("DELETE FROM worlds WHERE id = ?", (world_id,))
            return cur.rowcount > 0

    # --- Chat CRUD ---

    def add_chat_message(self, world_id: int, player_id: int, message: str) -> ChatMessage:
        """Insert a chat message."""
        if not message:
            raise ValueError("message cannot be empty")
        with self._get_conn() as conn:
            cur = conn.execute(
                "INSERT INTO chat_messages (world_id, player_id, message, timestamp) VALUES (?, ?, ?, ?)",
                (world_id, player_id, message, datetime.utcnow().isoformat())
            )
            msg_id = cur.lastrowid
        return self.get_chat_message(msg_id)

    def get_chat_message(self, message_id: int) -> Optional[ChatMessage]:
        """Fetch a chat message by ID."""
        with self._get_conn() as conn:
            row = conn.execute("SELECT * FROM chat_messages WHERE id = ?", (message_id,)).fetchone()
        return self._row_to_chat(row) if row else None

    def get_chat_messages(self, world_id: int, limit: int = 100, offset: int = 0) -> List[ChatMessage]:
        """Fetch recent chat messages for a world."""
        if limit < 0 or offset < 0:
            raise ValueError("limit and offset must be non-negative")
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE world_id = ? ORDER BY timestamp DESC LIMIT ? OFFSET ?",
                (world_id, limit, offset)
            ).fetchall()
        return [self._row_to_chat(row) for row in rows]

    # --- Helpers ---

    @staticmethod
    def _row_to_player(row: sqlite3.Row) -> Player:
        return Player(
            id=row["id"],
            username=row["username"],
            password_hash=row["password_hash"],
            faction=row["faction"],
            gold=row["gold"],
            x=row["x"],
            y=row["y"],
            created_at=datetime.fromisoformat(row["created_at"])
        )

    @staticmethod
    def _row_to_world(row: sqlite3.Row) -> World:
        return World(
            id=row["id"],
            name=row["name"],
            max_players=row["max_players"],
            created_at=datetime.fromisoformat(row["created_at"])
        )

    @staticmethod
    def _row_to_chat(row: sqlite3.Row) -> ChatMessage:
        return ChatMessage(
            id=row["id"],
            world_id=row["world_id"],
            player_id=row["player_id"],
            message=row["message"],
            timestamp=datetime.fromisoformat(row["timestamp"])
        )

    def close(self):
        """Close the underlying connection."""
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()