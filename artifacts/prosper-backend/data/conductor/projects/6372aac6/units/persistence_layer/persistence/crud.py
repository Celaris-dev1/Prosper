"""CRUD helpers for Celaris persistence layer."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from .db import get_connection

# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------

def create_player(
    username: str,
    email: str,
    password_hash: str,
    db_path=None,
) -> int:
    """Insert a new player and return the player ID."""
    if not username or not email or not password_hash:
        raise ValueError("username, email, and password_hash are required")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "INSERT INTO players (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        conn.commit()
        return cursor.lastrowid

def get_player_by_id(player_id: int, db_path=None) -> Optional[Dict[str, Any]]:
    """Fetch a player by ID."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, email, password_hash, created_at, last_login FROM players WHERE id = ?",
            (player_id,),
        ).fetchone()
        return dict(row) if row else None

def get_player_by_username(username: str, db_path=None) -> Optional[Dict[str, Any]]:
    """Fetch a player by username."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, username, email, password_hash, created_at, last_login FROM players WHERE username = ?",
            (username,),
        ).fetchone()
        return dict(row) if row else None

def update_player(player_id: int, db_path=None, **fields) -> bool:
    """Update player fields (username, email, password_hash, last_login)."""
    allowed = {"username", "email", "password_hash", "last_login"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [player_id]
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE players SET {set_clause} WHERE id = ?",
            values,
        )
        conn.commit()
        return cursor.rowcount > 0

def delete_player(player_id: int, db_path=None) -> bool:
    """Delete a player and cascade to sessions/inventory."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
        conn.commit()
        return cursor.rowcount > 0

# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

def create_session(
    player_id: int,
    ttl_seconds: int = 3600,
    db_path=None,
) -> Dict[str, str]:
    """Create a new session and return its id and token."""
    session_id = str(uuid.uuid4())
    token = str(uuid.uuid4())
    now = datetime.now(timezone.utc)
    expires_at = (now + timedelta(seconds=ttl_seconds)).isoformat()
    with get_connection(db_path) as conn:
        conn.execute(
            "INSERT INTO sessions (id, player_id, token, expires_at) VALUES (?, ?, ?, ?)",
            (session_id, player_id, token, expires_at),
        )
        conn.commit()
    return {"id": session_id, "token": token, "expires_at": expires_at}

def get_session_by_token(token: str, db_path=None) -> Optional[Dict[str, Any]]:
    """Fetch a session by token, checking expiry."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT id, player_id, token, created_at, expires_at FROM sessions WHERE token = ?",
            (token,),
        ).fetchone()
        if not row:
            return None
        session = dict(row)
        # Check expiry
        expires_at = datetime.fromisoformat(session["expires_at"])
        if expires_at < datetime.now(timezone.utc):
            # Delete expired session
            conn.execute("DELETE FROM sessions WHERE id = ?", (session["id"],))
            conn.commit()
            return None
        return session

def delete_session(session_id: str, db_path=None) -> bool:
    """Delete a session by ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        conn.commit()
        return cursor.rowcount > 0

def delete_expired_sessions(db_path=None) -> int:
    """Delete all expired sessions and return count."""
    now = datetime.now(timezone.utc).isoformat()
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        conn.commit()
        return cursor.rowcount

# ---------------------------------------------------------------------------
# Inventory
# ---------------------------------------------------------------------------

def add_inventory_item(
    player_id: int,
    item_type: str,
    quantity: int = 1,
    metadata: Optional[str] = None,
    db_path=None,
) -> int:
    """Add an inventory item (or increment if exists) and return the inventory row ID."""
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    with get_connection(db_path) as conn:
        # Check if item already exists for this player
        existing = conn.execute(
            "SELECT id, quantity FROM inventory WHERE player_id = ? AND item_type = ?",
            (player_id, item_type),
        ).fetchone()
        if existing:
            new_qty = existing["quantity"] + quantity
            conn.execute(
                "UPDATE inventory SET quantity = ?, metadata = ? WHERE id = ?",
                (new_qty, metadata, existing["id"]),
            )
            conn.commit()
            return existing["id"]
        else:
            cursor = conn.execute(
                "INSERT INTO inventory (player_id, item_type, quantity, metadata) VALUES (?, ?, ?, ?)",
                (player_id, item_type, quantity, metadata),
            )
            conn.commit()
            return cursor.lastrowid

def get_inventory(player_id: int, db_path=None) -> List[Dict[str, Any]]:
    """Fetch all inventory items for a player."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT id, player_id, item_type, quantity, metadata FROM inventory WHERE player_id = ?",
            (player_id,),
        ).fetchall()
        return [dict(row) for row in rows]

def update_inventory_item(
    inventory_id: int,
    quantity: Optional[int] = None,
    metadata: Optional[str] = None,
    db_path=None,
) -> bool:
    """Update quantity and/or metadata for an inventory item."""
    updates = {}
    if quantity is not None:
        if quantity < 0:
            raise ValueError("quantity cannot be negative")
        updates["quantity"] = quantity
    if metadata is not None:
        updates["metadata"] = metadata
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [inventory_id]
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            f"UPDATE inventory SET {set_clause} WHERE id = ?",
            values,
        )
        conn.commit()
        return cursor.rowcount > 0

def delete_inventory_item(inventory_id: int, db_path=None) -> bool:
    """Delete an inventory item by ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM inventory WHERE id = ?", (inventory_id,))
        conn.commit()
        return cursor.rowcount > 0

# ---------------------------------------------------------------------------
# World State
# ---------------------------------------------------------------------------

def set_world_state(key: str, value: str, db_path=None) -> None:
    """Upsert a world state key-value pair."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO world_state (key, value, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP
            """,
            (key, value),
        )
        conn.commit()

def get_world_state(key: str, db_path=None) -> Optional[str]:
    """Fetch a world state value by key."""
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT value FROM world_state WHERE key = ?",
            (key,),
        ).fetchone()
        return row["value"] if row else None

def delete_world_state(key: str, db_path=None) -> bool:
    """Delete a world state key."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM world_state WHERE key = ?", (key,))
        conn.commit()
        return cursor.rowcount > 0