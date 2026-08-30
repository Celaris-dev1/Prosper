python
"""
Inventory state management: holds items, equipment slots, and operations.
"""

from typing import Dict, Optional, List
from .constants import (
    MAX_INVENTORY_SLOTS,
    MAX_STACK_SIZE,
    SLOT_WEAPON,
    SLOT_ARMOR,
    SLOT_HELMET,
    SLOT_SHIELD,
    SLOT_BOOTS,
    SLOT_ACCESSORY,
    ITEM_CATALOG
)


class InventoryState:
    def __init__(self, player_id: str):
        self.player_id = player_id
        # Backpack slots: list of (item_id, quantity) or None
        self.slots: List[Optional[tuple]] = [None] * MAX_INVENTORY_SLOTS
        # Equipment: slot_name -> item_id or None
        self.equipment: Dict[str, Optional[str]] = {
            SLOT_WEAPON: None,
            SLOT_ARMOR: None,
            SLOT_HELMET: None,
            SLOT_SHIELD: None,
            SLOT_BOOTS: None,
            SLOT_ACCESSORY: None
        }

    def _find_item_slot(self, item_id: str) -> Optional[int]:
        """Find first slot containing item_id (with quantity > 0)."""
        for i, slot in enumerate(self.slots):
            if slot and slot[0] == item_id and slot[1] > 0:
                return i
        return None

    def add_item(self, item_id: str, quantity: int = 1) -> bool:
        """
        Add item to inventory. Returns True if successful.
        Handles stacking for stackable items.
        """
        if item_id not in ITEM_CATALOG:
            return False
        item_def = ITEM_CATALOG[item_id]
        if quantity <= 0:
            return False

        if item_def["stackable"]:
            # Try to stack onto existing slots
            remaining = quantity
            for i, slot in enumerate(self.slots):
                if not slot:
                    continue
                existing_id, existing_qty = slot
                if existing_id == item_id and existing_qty < item_def["max_stack"]:
                    space = item_def["max_stack"] - existing_qty
                    add = min(space, remaining)
                    self.slots[i] = (existing_id, existing_qty + add)
                    remaining -= add
                    if remaining == 0:
                        return True
            # Need new slots for remaining
            while remaining > 0:
                empty = self._find_empty_slot()
                if empty is None:
                    return False  # inventory full
                add = min(item_def["max_stack"], remaining)
                self.slots[empty] = (item_id, add)
                remaining -= add
            return True
        else:
            # Non-stackable: each item takes one slot
            for _ in range(quantity):
                empty = self._find_empty_slot()
                if empty is None:
                    return False
                self.slots[empty] = (item_id, 1)
            return True

    def _find_empty_slot(self) -> Optional[int]:
        for i, slot in enumerate(self.slots):
            if slot is None:
                return i
        return None

    def remove_item(self, item_id: str, quantity: int = 1) -> bool:
        """
        Remove item from inventory. Returns True if enough items removed.
        """
        if quantity <= 0:
            return False
        remaining = quantity
        for i, slot in enumerate(self.slots):
            if not slot:
                continue
            existing_id, existing_qty = slot
            if existing_id == item_id:
                remove = min(existing_qty, remaining)
                new_qty = existing_qty - remove
                if new_qty == 0:
                    self.slots[i] = None
                else:
                    self.slots[i] = (existing_id, new_qty)
                remaining -= remove
                if remaining == 0:
                    return True
        return remaining == 0

    def get_item_count(self, item_id: str) -> int:
        total = 0
        for slot in self.slots:
            if slot and slot[0] == item_id:
                total += slot[1]
        return total

    def equip_item(self, slot: str, item_id: str) -> bool:
        """
        Equip an item from backpack into the given slot.
        Item must exist in inventory and match slot type.
        """
        if slot not in self.equipment:
            return False
        if item_id not in ITEM_CATALOG:
            return False
        item_def = ITEM_CATALOG[item_id]
        if item_def["equipment_slot"] != slot:
            return False

        # Find item in backpack
        idx = self._find_item_slot(item_id)
        if idx is None:
            return False

        # If slot already has an item, swap (put old back to backpack)
        old_item = self.equipment[slot]
        if old_item:
            # Add old item back to backpack
            if not self.add_item(old_item, 1):
                return False  # no space for swap
            # Remove old item from equipment
            self.equipment[slot] = None

        # Remove item from backpack (quantity 1)
        self.remove_item(item_id, 1)
        self.equipment[slot] = item_id
        return True

    def unequip_item(self, slot: str) -> bool:
        """Unequip item from slot and put back to backpack."""
        if slot not in self.equipment:
            return False
        item_id = self.equipment[slot]
        if item_id is None:
            return False
        if not self.add_item(item_id, 1):
            return False  # no space
        self.equipment[slot] = None
        return True

    def to_dict(self) -> dict:
        """Serialize for persistence."""
        return {
            "player_id": self.player_id,
            "slots": [list(s) if s else None for s in self.slots],
            "equipment": self.equipment.copy()
        }

    @classmethod
    def from_dict(cls, data: dict) -> "InventoryState":
        state = cls(data["player_id"])
        state.slots = [tuple(s) if s else None for s in data["slots"]]
        state.equipment = data["equipment"].copy()
        return state