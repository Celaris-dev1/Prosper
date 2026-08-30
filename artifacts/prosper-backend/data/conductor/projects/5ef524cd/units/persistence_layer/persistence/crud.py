import sqlite3
from typing import Optional, Dict, List, Any

# Players
def create_player(conn: sqlite3.Connection, username: str, password_hash: str) -> int:
    """Insert a new player and return the player id."""
    if not username or not password_hash:
        raise ValueError("username and password_hash cannot be empty")
    cur = conn.execute(
        "INSERT INTO players (username, password_hash) VALUES (?, ?)",
        (username, password_hash)
    )
    conn.commit()
    return cur.lastrowid

def get_player_by_username(conn: sqlite3.Connection, username: str) -> Optional[Dict[str, Any]]:
    """Fetch a player by username."""
    cur = conn.execute("SELECT * FROM players WHERE username = ?", (username,))
    row = cur.fetchone()
    return dict(row) if row else None

def get_player_by_id(conn: sqlite3.Connection, player_id: int) -> Optional[Dict[str, Any]]:
    """Fetch a player by id."""
    cur = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,))
    row = cur.fetchone()
    return dict(row) if row else None

def update_player(conn: sqlite3.Connection, player_id: int, **fields) -> bool:
    """Update player fields. Returns True if a row was updated."""
    allowed = {"username", "password_hash", "last_login"}
    updates = {k: v for k, v in fields.items() if k in allowed}
    if not updates:
        return False
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [player_id]
    cur = conn.execute(f"UPDATE players SET {set_clause} WHERE id = ?", values)
    conn.commit()
    return cur.rowcount > 0

def delete_player(conn: sqlite3.Connection, player_id: int) -> bool:
    """Delete a player. Returns True if a row was deleted."""
    cur = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
    conn.commit()
    return cur.rowcount > 0

# Sessions
def create_session(conn: sqlite3.Connection, player_id: int, token: str, expires_at: str) -> int:
    """Insert a new session and return the session id."""
    if not token:
        raise ValueError("token cannot be empty")
    cur = conn.execute(
        "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
        (player_id, token, expires_at)
    )
    conn.commit()
    return cur.lastrowid

def get_session(conn: sqlite3.Connection, token: str) -> Optional[Dict[str, Any]]:
    """Fetch a session by token."""
    cur = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,))
    row = cur.fetchone()
    return dict(row) if row else None

def delete_session(conn: sqlite3.Connection, token: str) -> bool:
    """Delete a session by token. Returns True if a row was deleted."""
    cur = conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()
    return cur.rowcount > 0

# Inventory
def add_inventory_item(conn: sqlite3.Connection, player_id: int, item_type: str, quantity: int) -> bool:
    """Add quantity to an inventory item (upsert). Returns True if inserted or updated."""
    if quantity < 0:
        raise ValueError("quantity must be non-negative")
    # Try update first
    cur = conn.execute(
        "UPDATE inventory SET quantity = quantity + ?, updated_at = CURRENT_TIMESTAMP WHERE player_id = ? AND item_type = ?",
        (quantity, player_id, item_type)
    )
    if cur.rowcount == 0:
        # Insert new row
        cur = conn.execute(
            "INSERT INTO inventory (player_id, item_type, quantity) VALUES (?, ?, ?)",
            (player_id, item_type, quantity)
        )
    conn.commit()
    return True

def get_inventory(conn: sqlite3.Connection, player_id: int) -> List[Dict[str, Any]]:
    """Fetch all inventory items for a player."""
    cur = conn.execute("SELECT item_type, quantity FROM inventory WHERE player_id = ?", (player_id,))
    rows = cur.fetchall()
    return [dict(row) for row in rows]

def update_inventory_quantity(conn: sqlite3.Connection, player_id: int, item_type: str, quantity: int) -> bool:
    """Set the exact quantity for an inventory item. Returns True if updated."""
    if quantity < 0:
        raise ValueError("quantity must be non-negative")
    cur = conn.execute(
        "UPDATE inventory SET quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE player_id = ? AND item_type = ?",
        (quantity, player_id, item_type)
    )
    conn.commit()
    return cur.rowcount > 0

# World state
def get_world_state(conn: sqlite3.Connection) -> Optional[Dict[str, Any]]:
    """Fetch the world state (single row)."""
    cur = conn.execute("SELECT state_json, updated_at FROM world_state WHERE id = 1")
    row = cur.fetchone()
    return dict(row) if row else None

def set_world_state(conn: sqlite3.Connection, state_json: str) -> bool:
    """Insert or update the world state. Returns True on success."""
    cur = conn.execute(
        "INSERT INTO world_state (id, state_json) VALUES (1, ?) ON CONFLICT(id) DO UPDATE SET state_json = excluded.state_json, updated_at = CURRENT_TIMESTAMP",
        (state_json,)
    )
    conn.commit()
    return cur.rowcount > 0