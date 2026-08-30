"""
Inventory container with slot management and stacking.
"""
from typing import Dict, List, Optional
from .item import Item


class InventorySlot:
    """A single slot in the inventory holding a stack of items."""
    def __init__(self, item: Item, quantity: int = 1):
        self.item = item
        self.quantity = quantity

    def add(self, amount: int) -> int:
        """Add items to slot, returns remainder that couldn't fit."""
        if not self.item.stackable:
            raise ValueError("Cannot stack non-stackable items")
        space = self.item.max_stack - self.quantity
        to_add = min(amount, space)
        self.quantity += to_add
        return amount - to_add

    def remove(self, amount: int) -> int:
        """Remove items from slot, returns actual removed."""
        removed = min(self.quantity, amount)
        self.quantity -= removed
        return removed

    def is_empty(self) -> bool:
        return self.quantity <= 0

    def __repr__(self):
        return f"InventorySlot({self.item.item_id}, qty={self.quantity})"


class Inventory:
    """Main inventory with a fixed number of slots and equipment slots."""
    def __init__(self, capacity: int = 30):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self.slots: List[Optional[InventorySlot]] = [None] * capacity

    def add_item(self, item: Item, quantity: int = 1) -> int:
        """Add item(s) to inventory, returns leftover quantity that couldn't be added."""
        if quantity <= 0:
            return 0
        if item.stackable:
            # Try to stack into existing non-full stacks
            for slot in self.slots:
                if slot and slot.item == item and slot.quantity < item.max_stack:
                    quantity = slot.add(quantity)
                    if quantity == 0:
                        return 0
        # Find empty slots
        for i, slot in enumerate(self.slots):
            if slot is None:
                new_qty = min(quantity, item.max_stack)
                self.slots[i] = InventorySlot(item, new_qty)
                quantity -= new_qty
                if quantity == 0:
                    return 0
                # If non-stackable, we only allow one per slot
                if not item.stackable:
                    # If quantity still >0, we need more empty slots, continue loop
                    pass
        return quantity

    def remove_item(self, item: Item, quantity: int = 1) -> int:
        """Remove item(s), returns actual removed."""
        if quantity <= 0:
            return 0
        removed_total = 0
        for i, slot in enumerate(self.slots):
            if slot and slot.item == item:
                removed = slot.remove(quantity - removed_total)
                removed_total += removed
                if slot.is_empty():
                    self.slots[i] = None
                if removed_total == quantity:
                    break
        return removed_total

    def get_quantity(self, item: Item) -> int:
        """Total quantity of item in inventory."""
        return sum(slot.quantity for slot in self.slots if slot and slot.item == item)

    def get_slots(self) -> List[Optional[InventorySlot]]:
        return self.slots

    def to_dict(self) -> dict:
        """Serialize inventory state."""
        return {
            "capacity": self.capacity,
            "slots": [
                {
                    "item_id": slot.item.item_id,
                    "quantity": slot.quantity
                } if slot else None
                for slot in self.slots
            ]
        }

    @classmethod
    def from_dict(cls, data: dict, item_catalog: Dict[str, Item]) -> "Inventory":
        """Deserialize inventory state."""
        inv = cls(data.get("capacity", 30))
        slot_data = data.get("slots", [])
        for i, s in enumerate(slot_data):
            if s is not None:
                item = item_catalog.get(s["item_id"])
                if item:
                    inv.slots[i] = InventorySlot(item, s["quantity"])
        return inv

    def __repr__(self):
        return f"Inventory(capacity={self.capacity}, used={sum(1 for s in self.slots if s)})"