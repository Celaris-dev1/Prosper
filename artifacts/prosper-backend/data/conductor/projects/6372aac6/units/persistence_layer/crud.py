import sqlite3
from typing import Optional, List, Dict, Any
from db import db_connection
from models import Player, Session, InventoryItem, WorldState

# Player CRUD
def create_player(username: str, email: str, password_hash: str) -> int:
    with db_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO players (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash)
        )
        return cursor.lastrowid

def get_player(player_id: int) -> Optional[Player]:
    with db_connection() as conn:
        row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
        if row:
            return Player(**row)
        return None

def get_player_by_username(username: str) -> Optional[Player]:
    with db_connection() as conn:
        row = conn.execute("SELECT * FROM players WHERE username = ?", (username,)).fetchone()
        if row:
            return Player(**row)
        return None

def update_player(player_id: int, username: Optional[str] = None, email: Optional[str] = None, password_hash: Optional[str] = None) -> bool:
    with db_connection() as conn:
        # Build dynamic update with only provided fields
        updates = []
        values = []
        if username is not None:
            updates.append("username = ?")
            values.append(username)
        if email is not None:
            updates.append("email = ?")
            values.append(email)
        if password_hash is not None:
            updates.append("password_hash = ?")
            values.append(password_hash)
        if not updates:
            return False
        updates.append("updated_at = CURRENT_TIMESTAMP")
        values.append(player_id)
        cursor = conn.execute(f"UPDATE players SET {', '.join(updates)} WHERE id = ?", values)
        return cursor.rowcount > 0

def delete_player(player_id: int) -> bool:
    with db_connection() as conn:
        cursor = conn.execute("DELETE FROM players WHERE id = ?", (player_id,))
        return cursor.rowcount > 0

# Session CRUD
def create_session(token: str, player_id: int, expires_at: str) -> None:
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO sessions (token, player_id, expires_at) VALUES (?, ?, ?)",
            (token, player_id, expires_at)
        )

def get_session(token: str) -> Optional[Session]:
    with db_connection() as conn:
        row = conn.execute("SELECT * FROM sessions WHERE token = ?", (token,)).fetchone()
        if row:
            return Session(**row)
        return None

def delete_session(token: str) -> bool:
    with db_connection() as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        return cursor.rowcount > 0

def delete_expired_sessions() -> int:
    with db_connection() as conn:
        cursor = conn.execute("DELETE FROM sessions WHERE expires_at < CURRENT_TIMESTAMP")
        return cursor.rowcount

# Inventory CRUD
def add_inventory_item(player_id: int, item_type: str, quantity: int = 1, metadata: str = None) -> int:
    with db_connection() as conn:
        cursor = conn.execute(
            "INSERT INTO inventory (player_id, item_type, quantity, metadata) VALUES (?, ?, ?, ?)",
            (player_id, item_type, quantity, metadata)
        )
        return cursor.lastrowid

def get_inventory(player_id: int) -> List[InventoryItem]:
    with db_connection() as conn:
        rows = conn.execute("SELECT * FROM inventory WHERE player_id = ?", (player_id,)).fetchall()
        return [InventoryItem(**row) for row in rows]

def update_inventory_quantity(item_id: int, quantity: int) -> bool:
    with db_connection() as conn:
        cursor = conn.execute("UPDATE inventory SET quantity = ? WHERE id = ?", (quantity, item_id))
        return cursor.rowcount > 0

def delete_inventory_item(item_id: int) -> bool:
    with db_connection() as conn:
        cursor = conn.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
        return cursor.rowcount > 0

# World State CRUD
def get_world_state(key: str) -> Optional[WorldState]:
    with db_connection() as conn:
        row = conn.execute("SELECT * FROM world_state WHERE key = ?", (key,)).fetchone()
        if row:
            return WorldState(**row)
        return None

def set_world_state(key: str, value: str) -> None:
    with db_connection() as conn:
        conn.execute(
            "INSERT INTO world_state (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
            (key, value)
        )

def delete_world_state(key: str) -> bool:
    with db_connection() as conn:
        cursor = conn.execute("DELETE FROM world_state WHERE key = ?", (key,))
        return cursor.rowcount > 0