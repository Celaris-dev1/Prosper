"""
InventoryManager: high-level operations, persistence integration.
"""
from typing import Dict, Optional
from .item import Item
from .inventory import Inventory
from .equipment import Equipment, EquipmentType
from .loot import LootTable, LootDrop


class InventoryManager:
    """
    Manages player inventories and equipment.
    Uses a persistence repository (provided by persistence_layer) to load/save state.
    """
    def __init__(self, player_id: str, item_catalog: Dict[str, Item],
                 inventory_repo, capacity: int = 30):
        """
        inventory_repo: object with methods:
            - get_inventory(player_id) -> dict
            - save_inventory(player_id, inventory_dict) -> None
            - get_equipment(player_id) -> dict
            - save_equipment(player_id, equipment_dict) -> None
        """
        self.player_id = player_id
        self.item_catalog = item_catalog
        self.inventory_repo = inventory_repo
        self.capacity = capacity
        self.inventory = self._load_inventory()
        self.equipment = self._load_equipment()

    def _load_inventory(self) -> Inventory:
        data = self.inventory_repo.get_inventory(self.player_id)
        if data:
            return Inventory.from_dict(data, self.item_catalog)
        return Inventory(self.capacity)

    def _load_equipment(self) -> Equipment:
        data = self.inventory_repo.get_equipment(self.player_id)
        if data:
            return Equipment.from_dict(data, self.item_catalog)
        return Equipment()

    def save(self):
        """Persist current state."""
        self.inventory_repo.save_inventory(self.player_id, self.inventory.to_dict())
        self.inventory_repo.save_equipment(self.player_id, self.equipment.to_dict())

    def add_item(self, item: Item, quantity: int = 1) -> int:
        """Add item(s), returns leftover."""
        leftover = self.inventory.add_item(item, quantity)
        self.save()
        return leftover

    def remove_item(self, item: Item, quantity: int = 1) -> int:
        """Remove item(s), returns actually removed."""
        removed = self.inventory.remove_item(item, quantity)
        self.save()
        return removed

    def equip_item(self, item: Item) -> bool:
        """Equip item from inventory to equipment slot."""
        # Remove one from inventory
        if self.inventory.remove_item(item, 1) == 1:
            # Unequip any existing item in that slot and add back to inventory
            slot_type = EquipmentType(item.item_type)
            old_item = self.equipment.unequip(slot_type)
            if old_item:
                self.inventory.add_item(old_item, 1)
            # Equip new item
            if self.equipment.equip(item):
                self.save()
                return True
            else:
                # Rollback: add item back to inventory
                self.inventory.add_item(item, 1)
                self.save()
                return False
        return False

    def unequip_item(self, slot_type: EquipmentType) -> Optional[Item]:
        """Unequip item from slot and add to inventory."""
        item = self.equipment.unequip(slot_type)
        if item:
            self.inventory.add_item(item, 1)
            self.save()
        return item

    def get_inventory_slots(self):
        return self.inventory.get_slots()

    def get_equipped_items(self):
        return self.equipment.get_equipped()

    def apply_loot_drop(self, drop: LootDrop) -> Dict[str, int]:
        """Apply a loot drop to inventory, returns dict of item_id -> quantity added."""
        results = {}
        for item, qty in drop.generate():
            leftover = self.add_item(item, qty)
            added = qty - leftover
            if added > 0:
                results[item.item_id] = results.get(item.item_id, 0) + added
        return results