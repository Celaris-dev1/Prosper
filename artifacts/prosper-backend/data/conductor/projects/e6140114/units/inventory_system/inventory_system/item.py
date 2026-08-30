"""
Item model with stacking rules and metadata.
"""
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class Item:
    """Represents a distinct item type in the game."""
    item_id: str
    name: str
    description: str = ""
    stackable: bool = False
    max_stack: int = 1
    item_type: str = "misc"  # weapon, armor, consumable, material, etc.
    value: int = 0
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.item_id:
            raise ValueError("item_id cannot be empty")
        if self.max_stack < 1:
            raise ValueError("max_stack must be at least 1")
        if self.stackable and self.max_stack == 1:
            raise ValueError("stackable items must have max_stack > 1")

    def __hash__(self):
        return hash(self.item_id)

    def __eq__(self, other):
        if isinstance(other, Item):
            return self.item_id == other.item_id
        return False