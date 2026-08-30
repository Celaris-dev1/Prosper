"""
Inventory System for Coop Arena Shooter.
Handles item storage, equipment slots, loot drops, and item stacking.
Persists to server via a sync callback (simulated).
"""

from __future__ import annotations
from typing import Dict, List, Optional, Tuple, Callable, Any
import uuid
import json


class Item:
    """Represents a single item type with stackable properties."""
    def __init__(
        self,
        item_id: str,
        name: str,
        item_type: str,  # weapon, armor, consumable, material, etc.
        stackable: bool = False,
        max_stack: int = 1,
        stats: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.id = item_id
        self.name = name
        self.type = item_type
        self.stackable = stackable
        self.max_stack = max_stack if stackable else 1
        self.stats = stats or {}

    def __repr__(self) -> str:
        return f"Item({self.id}, {self.name})"


class Inventory:
    """Manages item stacks and equipment slots for a single player."""
    def __init__(self, max_slots: int = 20) -> None:
        self.max_slots = max_slots
        self.slots: List[Optional[Tuple[Item, int]]] = [None] * max_slots
        self.equipped: Dict[str, Item] = {}  # slot -> item (weapon, armor, etc.)

    def add_item(self, item: Item, quantity: int = 1) -> bool:
        """Add item(s) to inventory. Returns True if fully added."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive.")
        if not item.stackable and quantity != 1:
            raise ValueError("Non-stackable items can only be added one at a time.")

        remaining = quantity
        # Try to stack onto existing stacks
        if item.stackable:
            for i, slot in enumerate(self.slots):
                if slot and slot[0].id == item.id and slot[1] < slot[0].max_stack:
                    space = slot[0].max_stack - slot[1]
                    add = min(space, remaining)
                    slot = (slot[0], slot[1] + add)
                    self.slots[i] = slot
                    remaining -= add
                    if remaining == 0:
                        return True

        # Place in empty slots
        for i, slot in enumerate(self.slots):
            if slot is None:
                if item.stackable:
                    add = min(item.max_stack, remaining)
                    self.slots[i] = (item, add)
                    remaining -= add
                else:
                    self.slots[i] = (item, 1)
                    remaining -= 1
                if remaining == 0:
                    return True

        return remaining == 0  # False if not enough space

    def remove_item(self, slot_index: int, quantity: int = 1) -> Optional[Tuple[Item, int]]:
        """Remove items from a slot. Returns (item, removed_qty) or None."""
        if slot_index < 0 or slot_index >= len(self.slots):
            raise IndexError("Slot index out of range.")
        slot = self.slots[slot_index]
        if not slot:
            return None
        item, current_qty = slot
        if quantity > current_qty:
            raise ValueError("Cannot remove more than available.")
        if quantity == current_qty:
            self.slots[slot_index] = None
        else:
            self.slots[slot_index] = (item, current_qty - quantity)
        return (item, quantity)

    def equip_item(self, slot_index: int) -> bool:
        """Equip item from inventory slot into appropriate equipment slot."""
        if slot_index < 0 or slot_index >= len(self.slots):
            return False
        slot = self.slots[slot_index]
        if not slot:
            return False
        item, _ = slot
        if item.type not in ("weapon", "armor", "accessory"):
            return False  # Only equippable types
        # Remove from inventory
        self.remove_item(slot_index, 1)
        # Unequip previous item if any
        if item.type in self.equipped:
            old_item = self.equipped[item.type]
            self.add_item(old_item, 1)  # Return old to inventory
        self.equipped[item.type] = item
        return True

    def unequip_item(self, equipment_slot: str) -> bool:
        """Move equipped item back to inventory."""
        if equipment_slot not in self.equipped:
            return False
        item = self.equipped[equipment_slot]
        if self.add_item(item, 1):
            del self.equipped[equipment_slot]
            return True
        return False  # Inventory full

    def get_total_weight(self) -> int:
        """Sum of item quantities (for simplicity)."""
        total = sum(qty for slot in self.slots if slot for _, qty in [slot])
        return total

    def to_dict(self) -> Dict[str, Any]:
        """Serialize inventory for server sync."""
        return {
            "max_slots": self.max_slots,
            "slots": [
                {"item_id": slot[0].id, "quantity": slot[1]} if slot else None
                for slot in self.slots
            ],
            "equipped": {
                slot: item.id for slot, item in self.equipped.items()
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], item_registry: Dict[str, Item]) -> "Inventory":
        """Deserialize inventory from server data."""
        inv = cls(max_slots=data.get("max_slots", 20))
        for i, slot_data in enumerate(data.get("slots", [])):
            if slot_data is None:
                continue
            item = item_registry.get(slot_data["item_id"])
            if item:
                inv.slots[i] = (item, slot_data["quantity"])
        for slot, item_id in data.get("equipped", {}).items():
            item = item_registry.get(item_id)
            if item:
                inv.equipped[slot] = item
        return inv


class InventorySystem:
    """High-level service managing multiple inventories and loot drops."""
    def __init__(
        self,
        max_slots_per_player: int = 20,
        sync_callback: Optional[Callable[[str, Dict[str, Any]], None]] = None
    ) -> None:
        self.max_slots_per_player = max_slots_per_player
        self.inventories: Dict[str, Inventory] = {}
        self.item_registry: Dict[str, Item] = {}
        self.sync_callback = sync_callback  # (player_id, inventory_dict)

    def register_item(self, item: Item) -> None:
        """Add item definition to registry."""
        if item.id in self.item_registry:
            raise ValueError(f"Item {item.id} already registered.")
        self.item_registry[item.id] = item

    def get_or_create_inventory(self, player_id: str) -> Inventory:
        """Get inventory for player, create if missing."""
        if player_id not in self.inventories:
            self.inventories[player_id] = Inventory(self.max_slots_per_player)
        return self.inventories[player_id]

    def add_item_to_player(self, player_id: str, item: Item, quantity: int = 1) -> bool:
        """Add item to player's inventory and sync."""
        inv = self.get_or_create_inventory(player_id)
        result = inv.add_item(item, quantity)
        if result:
            self._sync(player_id, inv)
        return result

    def remove_item_from_player(self, player_id: str, slot_index: int, quantity: int = 1) -> bool:
        """Remove item from player's inventory and sync."""
        inv = self.get_or_create_inventory(player_id)
        try:
            removed = inv.remove_item(slot_index, quantity)
            if removed:
                self._sync(player_id, inv)
                return True
        except (IndexError, ValueError):
            return False
        return False

    def equip_item_for_player(self, player_id: str, slot_index: int) -> bool:
        """Equip item from inventory and sync."""
        inv = self.get_or_create_inventory(player_id)
        result = inv.equip_item(slot_index)
        if result:
            self._sync(player_id, inv)
        return result

    def unequip_item_for_player(self, player_id: str, equipment_slot: str) -> bool:
        """Unequip item and sync."""
        inv = self.get_or_create_inventory(player_id)
        result = inv.unequip_item(equipment_slot)
        if result:
            self._sync(player_id, inv)
        return result

    def generate_loot(self, player_id: str, loot_table: List[Tuple[Item, float, int]]) -> List[Item]:
        """Simulate loot drop. Each entry: (item, drop_chance, quantity). Returns dropped items."""
        import random
        dropped = []
        for item, chance, qty in loot_table:
            if random.random() < chance:
                if self.add_item_to_player(player_id, item, qty):
                    dropped.append(item)
        return dropped

    def _sync(self, player_id: str, inv: Inventory) -> None:
        """Persist inventory state via callback."""
        if self.sync_callback:
            data = inv.to_dict()
            self.sync_callback(player_id, data)

    def save_all(self) -> Dict[str, Dict[str, Any]]:
        """Serialize all inventories (for server storage)."""
        return {
            pid: inv.to_dict() for pid, inv in self.inventories.items()
        }

    def load_all(self, data: Dict[str, Dict[str, Any]]) -> None:
        """Load all inventories from serialized data."""
        for pid, inv_data in data.items():
            inv = Inventory.from_dict(inv_data, self.item_registry)
            self.inventories[pid] = inv


# ========== Usage Example ==========
if __name__ == "__main__":
    # Setup item registry
    items = [
        Item("sword", "Iron Sword", "weapon", stackable=False, stats={"damage": 10}),
        Item("potion", "Health Potion", "consumable", stackable=True, max_stack=10),
        Item("armor", "Leather Armor", "armor", stackable=False, stats={"defense": 5}),
    ]
    system = InventorySystem(sync_callback=lambda pid, data: print(f"Sync {pid}: {data}"))
    for item in items:
        system.register_item(item)

    # Add items to player "player1"
    system.add_item_to_player("player1", items[0])  # sword
    system.add_item_to_player("player1", items[1], 5)  # 5 potions
    system.add_item_to_player("player1", items[2])  # armor

    # Equip sword and armor
    system.equip_item_for_player("player1", 0)  # sword at slot 0
    system.equip_item_for_player("player1", 1)  # armor at slot 1 (after sword moved)

    # Drop loot
    loot_table = [(items[1], 0.5, 2)]  # 50% chance of 2 potions
    system.generate_loot("player1", loot_table)

    # Save and load
    saved = system.save_all()
    system2 = InventorySystem()
    for item in items:
        system2.register_item(item)
    system2.load_all(saved)
    print("Loaded inventories:", system2.inventories)