"""
CRUD helpers for players, sessions, inventory, and world_state.
All queries use parameterized statements to prevent SQL injection.
"""
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from .db import get_connection, init_db


# ---------- Players ----------

def create_player(conn: sqlite3.Connection, username: str) -> int:
    """Create a new player. Raises sqlite3.IntegrityError if username exists."""
    if not isinstance(username, str) or not username.strip():
        raise ValueError("username must be a non-empty string")
    cursor = conn.execute(
        "INSERT INTO players (username) VALUES (?)",
        (username.strip(),)
    )
    conn.commit()
    return cursor.lastrowid


def get_player(conn: sqlite3.Connection, player_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a player by ID."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    row = conn.execute(
        "SELECT id, username, created_at, updated_at FROM players WHERE id = ?",
        (player_id,)
    ).fetchone()
    return dict(row) if row else None


def get_player_by_username(conn: sqlite3.Connection, username: str) -> Optional[Dict[str, Any]]:
    """Fetch a player by username."""
    if not isinstance(username, str) or not username.strip():
        raise ValueError("username must be a non-empty string")
    row = conn.execute(
        "SELECT id, username, created_at, updated_at FROM players WHERE username = ?",
        (username.strip(),)
    ).fetchone()
    return dict(row) if row else None


def update_player_username(conn: sqlite3.Connection, player_id: int, new_username: str) -> bool:
    """Update a player's username. Returns True if updated, False if player not found."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(new_username, str) or not new_username.strip():
        raise ValueError("new_username must be a non-empty string")
    cursor = conn.execute(
        "UPDATE players SET username = ?, updated_at = datetime('now') WHERE id = ?",
        (new_username.strip(), player_id)
    )
    conn.commit()
    return cursor.rowcount > 0


def delete_player(conn: sqlite3.Connection, player_id: int) -> bool:
    """Delete a player and cascade to sessions/inventory. Returns True if deleted."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    cursor = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
    conn.commit()
    return cursor.rowcount > 0


# ---------- Sessions ----------

def create_session(conn: sqlite3.Connection, player_id: int, token: str, ttl_hours: int = 24) -> int:
    """Create a new session with an expiry time."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(token, str) or not token.strip():
        raise ValueError("token must be a non-empty string")
    if not isinstance(ttl_hours, int) or ttl_hours <= 0:
        raise ValueError("ttl_hours must be a positive integer")
    expires_at = (datetime.utcnow() + timedelta(hours=ttl_hours)).isoformat()
    cursor = conn.execute(
        "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
        (player_id, token.strip(), expires_at)
    )
    conn.commit()
    return cursor.lastrowid


def get_session(conn: sqlite3.Connection, token: str) -> Optional[Dict[str, Any]]:
    """Fetch a session by token, only if not expired."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("token must be a non-empty string")
    row = conn.execute(
        """SELECT id, player_id, token, created_at, expires_at
           FROM sessions
           WHERE token = ? AND expires_at > datetime('now')""",
        (token.strip(),)
    ).fetchone()
    return dict(row) if row else None


def delete_session(conn: sqlite3.Connection, token: str) -> bool:
    """Delete a session by token. Returns True if deleted."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("token must be a non-empty string")
    cursor = conn.execute("DELETE FROM sessions WHERE token = ?", (token.strip(),))
    conn.commit()
    return cursor.rowcount > 0


def delete_expired_sessions(conn: sqlite3.Connection) -> int:
    """Delete all expired sessions. Returns number of deleted rows."""
    cursor = conn.execute("DELETE FROM sessions WHERE expires_at <= datetime('now')")
    conn.commit()
    return cursor.rowcount


# ---------- Inventory ----------

def add_inventory_item(conn: sqlite3.Connection, player_id: int, item_type: str, quantity: int = 1) -> bool:
    """Add quantity to an inventory item. Creates if not exists. Returns True if changed."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(item_type, str) or not item_type.strip():
        raise ValueError("item_type must be a non-empty string")
    if not isinstance(quantity, int) or quantity <= 0:
        raise ValueError("quantity must be a positive integer")
    cursor = conn.execute(
        """INSERT INTO inventory (player_id, item_type, quantity)
           VALUES (?, ?, ?)
           ON CONFLICT(player_id, item_type)
           DO UPDATE SET quantity = quantity + excluded.quantity,
                         updated_at = datetime('now')""",
        (player_id, item_type.strip(), quantity)
    )
    conn.commit()
    return cursor.rowcount > 0


def get_inventory(conn: sqlite3.Connection, player_id: int) -> List[Dict[str, Any]]:
    """Fetch all inventory items for a player."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    rows = conn.execute(
        "SELECT item_type, quantity, updated_at FROM inventory WHERE player_id = ?",
        (player_id,)
    ).fetchall()
    return [dict(r) for r in rows]


def get_inventory_item(conn: sqlite3.Connection, player_id: int, item_type: str) -> Optional[Dict[str, Any]]:
    """Fetch a specific inventory item."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(item_type, str) or not item_type.strip():
        raise ValueError("item_type must be a non-empty string")
    row = conn.execute(
        "SELECT item_type, quantity, updated_at FROM inventory WHERE player_id = ? AND item_type = ?",
        (player_id, item_type.strip())
    ).fetchone()
    return dict(row) if row else None


def update_inventory_item(conn: sqlite3.Connection, player_id: int, item_type: str, quantity: int) -> bool:
    """Set the exact quantity for an inventory item. Returns True if updated."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(item_type, str) or not item_type.strip():
        raise ValueError("item_type must be a non-empty string")
    if not isinstance(quantity, int) or quantity < 0:
        raise ValueError("quantity must be a non-negative integer")
    cursor = conn.execute(
        """UPDATE inventory SET quantity = ?, updated_at = datetime('now')
           WHERE player_id = ? AND item_type = ?""",
        (quantity, player_id, item_type.strip())
    )
    conn.commit()
    return cursor.rowcount > 0


def remove_inventory_item(conn: sqlite3.Connection, player_id: int, item_type: str) -> bool:
    """Delete an inventory item entirely. Returns True if deleted."""
    if not isinstance(player_id, int) or player_id <= 0:
        raise ValueError("player_id must be a positive integer")
    if not isinstance(item_type, str) or not item_type.strip():
        raise ValueError("item_type must be a non-empty string")
    cursor = conn.execute(
        "DELETE FROM inventory WHERE player_id = ? AND item_type = ?",
        (player_id, item_type.strip())
    )
    conn.commit()
    return cursor.rowcount > 0


# ---------- World State ----------

def set_world_state(conn: sqlite3.Connection, key: str, value: str) -> bool:
    """Upsert a world state key-value pair. Returns True if inserted/updated."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError("key must be a non-empty string")
    if not isinstance(value, str):
        raise ValueError("value must be a string")
    cursor = conn.execute(
        """INSERT INTO world_state (key, value)
           VALUES (?, ?)
           ON CONFLICT(key)
           DO UPDATE SET value = excluded.value,
                         updated_at = datetime('now')""",
        (key.strip(), value)
    )
    conn.commit()
    return cursor.rowcount > 0


def get_world_state(conn: sqlite3.Connection, key: str) -> Optional[Dict[str, Any]]:
    """Fetch a world state entry by key."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError("key must be a non-empty string")
    row = conn.execute(
        "SELECT key, value, updated_at FROM world_state WHERE key = ?",
        (key.strip(),)
    ).fetchone()
    return dict(row) if row else None


def delete_world_state(conn: sqlite3.Connection, key: str) -> bool:
    """Delete a world state entry. Returns True if deleted."""
    if not isinstance(key, str) or not key.strip():
        raise ValueError("key must be a non-empty string")
    cursor = conn.execute("DELETE FROM world_state WHERE key = ?", (key.strip(),))
    conn.commit()
    return cursor.rowcount > 0