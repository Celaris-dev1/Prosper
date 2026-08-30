"""
Equipment slots for equipping items.
"""
from enum import Enum
from typing import Optional
from .item import Item


class EquipmentType(Enum):
    WEAPON = "weapon"
    ARMOR = "armor"
    ACCESSORY = "accessory"


class EquipmentSlot:
    """A slot that holds one equipment item."""
    def __init__(self, slot_type: EquipmentType):
        self.slot_type = slot_type
        self.item: Optional[Item] = None

    def equip(self, item: Item) -> bool:
        """Equip item if type matches, returns success."""
        if item.item_type != self.slot_type.value:
            return False
        self.item = item
        return True

    def unequip(self) -> Optional[Item]:
        """Remove and return equipped item."""
        item = self.item
        self.item = None
        return item

    def is_empty(self) -> bool:
        return self.item is None

    def to_dict(self) -> dict:
        return {
            "slot_type": self.slot_type.value,
            "item_id": self.item.item_id if self.item else None
        }

    @classmethod
    def from_dict(cls, data: dict, item_catalog: Dict[str, Item]) -> "EquipmentSlot":
        slot = cls(EquipmentType(data["slot_type"]))
        if data.get("item_id"):
            slot.item = item_catalog.get(data["item_id"])
        return slot


class Equipment:
    """Set of equipment slots for a player."""
    def __init__(self):
        self.slots = {
            EquipmentType.WEAPON: EquipmentSlot(EquipmentType.WEAPON),
            EquipmentType.ARMOR: EquipmentSlot(EquipmentType.ARMOR),
            EquipmentType.ACCESSORY: EquipmentSlot(EquipmentType.ACCESSORY),
        }

    def equip(self, item: Item) -> bool:
        """Equip item to appropriate slot, returns success."""
        slot = self.slots.get(EquipmentType(item.item_type))
        if slot:
            return slot.equip(item)
        return False

    def unequip(self, slot_type: EquipmentType) -> Optional[Item]:
        return self.slots[slot_type].unequip()

    def get_equipped(self) -> Dict[EquipmentType, Item]:
        return {st: slot.item for st, slot in self.slots.items() if slot.item}

    def to_dict(self) -> dict:
        return {st.value: slot.to_dict() for st, slot in self.slots.items()}

    @classmethod
    def from_dict(cls, data: dict, item_catalog: Dict[str, Item]) -> "Equipment":
        equip = cls()
        for slot_type_value, slot_data in data.items():
            st = EquipmentType(slot_type_value)
            slot = equip.slots[st]
            if slot_data.get("item_id"):
                slot.item = item_catalog.get(slot_data["item_id"])
        return equip