from typing import Any, Optional
from .database import DatabaseManager

class PlayerCRUD:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def create_player(self, username: str, password_hash: str, faction_id: Optional[int] = None) -> int:
        """Insert a new player and return the new ID."""
        cursor = self.db.execute(
            "INSERT INTO players (username, password_hash, faction_id) VALUES (?, ?, ?)",
            (username, password_hash, faction_id)
        )
        self.db.commit()
        return cursor.lastrowid

    def get_player(self, player_id: int) -> Optional[dict]:
        cursor = self.db.execute("SELECT * FROM players WHERE id = ?", (player_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def get_player_by_username(self, username: str) -> Optional[dict]:
        cursor = self.db.execute("SELECT * FROM players WHERE username = ?", (username,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def update_player(self, player_id: int, **fields) -> bool:
        allowed = {"faction_id", "level", "xp", "gold"}
        updates = {k: v for k, v in fields.items() if k in allowed}
        if not updates:
            return False
        set_clause = ", ".join(f"{k} = ?" for k in updates)
        values = list(updates.values()) + [player_id]
        cursor = self.db.execute(
            f"UPDATE players SET {set_clause}, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            tuple(values)
        )
        self.db.commit()
        return cursor.rowcount > 0

    def delete_player(self, player_id: int) -> bool:
        cursor = self.db.execute("DELETE FROM players WHERE id = ?", (player_id,))
        self.db.commit()
        return cursor.rowcount > 0

class SessionCRUD:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def create_session(self, player_id: int, token: str, expires_at: str) -> int:
        cursor = self.db.execute(
            "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
            (player_id, token, expires_at)
        )
        self.db.commit()
        return cursor.lastrowid

    def get_session(self, token: str) -> Optional[dict]:
        cursor = self.db.execute("SELECT * FROM sessions WHERE token = ?", (token,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def delete_session(self, token: str) -> bool:
        cursor = self.db.execute("DELETE FROM sessions WHERE token = ?", (token,))
        self.db.commit()
        return cursor.rowcount > 0

    def delete_expired_sessions(self) -> int:
        cursor = self.db.execute("DELETE FROM sessions WHERE expires_at < CURRENT_TIMESTAMP")
        self.db.commit()
        return cursor.rowcount

class InventoryCRUD:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def add_item(self, player_id: int, item_id: int, quantity: int = 1) -> int:
        # Check if item already exists for player, then update quantity
        cursor = self.db.execute(
            "SELECT id, quantity FROM inventory WHERE player_id = ? AND item_id = ?",
            (player_id, item_id)
        )
        row = cursor.fetchone()
        if row:
            new_qty = row["quantity"] + quantity
            self.db.execute(
                "UPDATE inventory SET quantity = ? WHERE id = ?",
                (new_qty, row["id"])
            )
            self.db.commit()
            return row["id"]
        else:
            cursor = self.db.execute(
                "INSERT INTO inventory (player_id, item_id, quantity) VALUES (?, ?, ?)",
                (player_id, item_id, quantity)
            )
            self.db.commit()
            return cursor.lastrowid

    def remove_item(self, player_id: int, item_id: int, quantity: int = 1) -> bool:
        cursor = self.db.execute(
            "SELECT id, quantity FROM inventory WHERE player_id = ? AND item_id = ?",
            (player_id, item_id)
        )
        row = cursor.fetchone()
        if not row:
            return False
        new_qty = row["quantity"] - quantity
        if new_qty <= 0:
            self.db.execute("DELETE FROM inventory WHERE id = ?", (row["id"],))
        else:
            self.db.execute("UPDATE inventory SET quantity = ? WHERE id = ?", (new_qty, row["id"]))
        self.db.commit()
        return True

    def get_inventory(self, player_id: int) -> list[dict]:
        cursor = self.db.execute("SELECT * FROM inventory WHERE player_id = ?", (player_id,))
        return [dict(row) for row in cursor.fetchall()]

class WorldStateCRUD:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def set_value(self, key: str, value: str) -> None:
        self.db.execute(
            "INSERT INTO world_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = CURRENT_TIMESTAMP",
            (key, value)
        )
        self.db.commit()

    def get_value(self, key: str) -> Optional[str]:
        cursor = self.db.execute("SELECT value FROM world_state WHERE key = ?", (key,))
        row = cursor.fetchone()
        return row["value"] if row else None

    def delete_key(self, key: str) -> bool:
        cursor = self.db.execute("DELETE FROM world_state WHERE key = ?", (key,))
        self.db.commit()
        return cursor.rowcount > 0