"""
Loot table and drop generation.
"""
import random
from typing import Dict, List, Tuple
from .item import Item


class LootTable:
    """Weighted list of item drops."""
    def __init__(self, entries: List[Tuple[Item, float]]):
        """
        entries: list of (item, weight)
        """
        if not entries:
            raise ValueError("Loot table cannot be empty")
        total_weight = sum(w for _, w in entries)
        if total_weight <= 0:
            raise ValueError("Total weight must be positive")
        self.entries = entries
        self.total_weight = total_weight

    def roll(self) -> Item:
        """Pick a random item based on weights."""
        r = random.uniform(0, self.total_weight)
        cumulative = 0.0
        for item, weight in self.entries:
            cumulative += weight
            if r <= cumulative:
                return item
        # Fallback (shouldn't happen)
        return self.entries[-1][0]


class LootDrop:
    """Generates loot drops based on a table and quantity rules."""
    def __init__(self, table: LootTable, min_drops: int = 1, max_drops: int = 1):
        self.table = table
        self.min_drops = min_drops
        self.max_drops = max_drops

    def generate(self) -> List[Tuple[Item, int]]:
        """Generate a list of (item, quantity) drops."""
        num_drops = random.randint(self.min_drops, self.max_drops)
        drops = []
        for _ in range(num_drops):
            item = self.table.roll()
            # Non-stackable items drop as single
            qty = 1
            if item.stackable:
                qty = random.randint(1, item.max_stack)
            drops.append((item, qty))
        return drops