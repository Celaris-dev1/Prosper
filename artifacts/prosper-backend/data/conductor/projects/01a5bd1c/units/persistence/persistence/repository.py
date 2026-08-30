"""
Repository functions for CRUD operations on game entities.
All queries use parameterized statements to prevent SQL injection.
"""
import uuid
from typing import List, Optional

from .db import db_session
from .models import Player, Faction, Item, InventoryEntry, Transaction


# ---------- Players ----------
def create_player(username: str, faction_id: Optional[str] = None) -> Player:
    """Create a new player."""
    player_id = str(uuid.uuid4())
    with db_session() as conn:
        conn.execute(
            "INSERT INTO players (id, username, faction_id) VALUES (?, ?, ?)",
            (player_id, username, faction_id)
        )
    return get_player(player_id)


def get_player(player_id: str) -> Optional[Player]:
    """Retrieve a player by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM players WHERE id = ?", (player_id,)).fetchone()
    if row is None:
        return None
    return Player(**dict(row))


def get_player_by_username(username: str) -> Optional[Player]:
    """Retrieve a player by username."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM players WHERE username = ?", (username,)).fetchone()
    if row is None:
        return None
    return Player(**dict(row))


def update_player(player: Player) -> None:
    """Update an existing player."""
    with db_session() as conn:
        conn.execute(
            """
            UPDATE players SET
                username = ?, faction_id = ?, level = ?, xp = ?, gold = ?,
                position_x = ?, position_y = ?, position_z = ?,
                health = ?, mana = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (player.username, player.faction_id, player.level, player.xp, player.gold,
             player.position_x, player.position_y, player.position_z,
             player.health, player.mana, player.id)
        )


def delete_player(player_id: str) -> None:
    """Delete a player by ID."""
    with db_session() as conn:
        conn.execute("DELETE FROM players WHERE id = ?", (player_id,))


# ---------- Factions ----------
def create_faction(name: str, description: Optional[str] = None) -> Faction:
    """Create a new faction."""
    faction_id = str(uuid.uuid4())
    with db_session() as conn:
        conn.execute(
            "INSERT INTO factions (id, name, description) VALUES (?, ?, ?)",
            (faction_id, name, description)
        )
    return get_faction(faction_id)


def get_faction(faction_id: str) -> Optional[Faction]:
    """Retrieve a faction by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM factions WHERE id = ?", (faction_id,)).fetchone()
    if row is None:
        return None
    return Faction(**dict(row))


def get_faction_by_name(name: str) -> Optional[Faction]:
    """Retrieve a faction by name."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM factions WHERE name = ?", (name,)).fetchone()
    if row is None:
        return None
    return Faction(**dict(row))


def update_faction(faction: Faction) -> None:
    """Update an existing faction."""
    with db_session() as conn:
        conn.execute(
            "UPDATE factions SET name = ?, description = ? WHERE id = ?",
            (faction.name, faction.description, faction.id)
        )


def delete_faction(faction_id: str) -> None:
    """Delete a faction by ID."""
    with db_session() as conn:
        conn.execute("DELETE FROM factions WHERE id = ?", (faction_id,))


# ---------- Items ----------
def create_item(name: str, description: Optional[str] = None,
                value: int = 0, weight: float = 0.0) -> Item:
    """Create a new item."""
    item_id = str(uuid.uuid4())
    with db_session() as conn:
        conn.execute(
            "INSERT INTO items (id, name, description, value, weight) VALUES (?, ?, ?, ?, ?)",
            (item_id, name, description, value, weight)
        )
    return get_item(item_id)


def get_item(item_id: str) -> Optional[Item]:
    """Retrieve an item by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        return None
    return Item(**dict(row))


def get_item_by_name(name: str) -> Optional[Item]:
    """Retrieve an item by name."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM items WHERE name = ?", (name,)).fetchone()
    if row is None:
        return None
    return Item(**dict(row))


def update_item(item: Item) -> None:
    """Update an existing item."""
    with db_session() as conn:
        conn.execute(
            "UPDATE items SET name = ?, description = ?, value = ?, weight = ? WHERE id = ?",
            (item.name, item.description, item.value, item.weight, item.id)
        )


def delete_item(item_id: str) -> None:
    """Delete an item by ID."""
    with db_session() as conn:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))


# ---------- Inventory ----------
def add_item_to_inventory(player_id: str, item_id: str, quantity: int = 1) -> InventoryEntry:
    """Add an item to a player's inventory."""
    entry_id = str(uuid.uuid4())
    with db_session() as conn:
        conn.execute(
            "INSERT INTO inventory (id, player_id, item_id, quantity) VALUES (?, ?, ?, ?)",
            (entry_id, player_id, item_id, quantity)
        )
    return get_inventory_entry(entry_id)


def get_inventory_entry(entry_id: str) -> Optional[InventoryEntry]:
    """Retrieve an inventory entry by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM inventory WHERE id = ?", (entry_id,)).fetchone()
    if row is None:
        return None
    return InventoryEntry(**dict(row))


def get_inventory_for_player(player_id: str) -> List[InventoryEntry]:
    """Retrieve all inventory entries for a player."""
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM inventory WHERE player_id = ?", (player_id,)).fetchall()
    return [InventoryEntry(**dict(row)) for row in rows]


def update_inventory_entry(entry: InventoryEntry) -> None:
    """Update an inventory entry."""
    with db_session() as conn:
        conn.execute(
            "UPDATE inventory SET quantity = ? WHERE id = ?",
            (entry.quantity, entry.id)
        )


def remove_inventory_entry(entry_id: str) -> None:
    """Delete an inventory entry."""
    with db_session() as conn:
        conn.execute("DELETE FROM inventory WHERE id = ?", (entry_id,))


# ---------- Transactions ----------
def create_transaction(from_player_id: Optional[str], to_player_id: Optional[str],
                       item_id: Optional[str], quantity: int = 0, gold: int = 0) -> Transaction:
    """Create a new transaction."""
    tx_id = str(uuid.uuid4())
    with db_session() as conn:
        conn.execute(
            """
            INSERT INTO transactions (id, from_player_id, to_player_id, item_id, quantity, gold)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (tx_id, from_player_id, to_player_id, item_id, quantity, gold)
        )
    return get_transaction(tx_id)


def get_transaction(tx_id: str) -> Optional[Transaction]:
    """Retrieve a transaction by ID."""
    with db_session() as conn:
        row = conn.execute("SELECT * FROM transactions WHERE id = ?", (tx_id,)).fetchone()
    if row is None:
        return None
    return Transaction(**dict(row))


def get_transactions_for_player(player_id: str) -> List[Transaction]:
    """Retrieve all transactions involving a player (as sender or receiver)."""
    with db_session() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions WHERE from_player_id = ? OR to_player_id = ?",
            (player_id, player_id)
        ).fetchall()
    return [Transaction(**dict(row)) for row in rows]