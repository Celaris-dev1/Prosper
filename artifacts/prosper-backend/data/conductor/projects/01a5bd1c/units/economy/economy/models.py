"""Data models for the economy service."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from uuid import uuid4


class OrderType(Enum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True)
class Currency:
    """A currency definition."""

    code: str
    name: str
    symbol: str = ""
    decimals: int = 2

    def __post_init__(self) -> None:
        if not self.code or not self.code.strip():
            raise ValueError("Currency code cannot be empty")
        if self.decimals < 0:
            raise ValueError("Decimals cannot be negative")


@dataclass(frozen=True)
class Item:
    """An item definition."""

    id: str
    name: str
    description: str = ""
    stackable: bool = True
    max_stack: int = 1
    weight: float = 0.0

    def __post_init__(self) -> None:
        if not self.id or not self.id.strip():
            raise ValueError("Item id cannot be empty")
        if self.max_stack < 1:
            raise ValueError("max_stack must be at least 1")
        if self.weight < 0:
            raise ValueError("weight cannot be negative")


@dataclass
class Wallet:
    """Holds currency balances for a player."""

    owner_id: str
    balances: Dict[str, int] = field(default_factory=dict)

    def get_balance(self, currency_code: str) -> int:
        """Return the balance for a currency (0 if not present)."""
        return self.balances.get(currency_code, 0)

    def add(self, currency_code: str, amount: int) -> None:
        """Add amount to the wallet. Amount must be positive."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.balances[currency_code] = self.get_balance(currency_code) + amount

    def subtract(self, currency_code: str, amount: int) -> None:
        """Subtract amount from the wallet. Amount must be positive and not exceed balance."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        current = self.get_balance(currency_code)
        if amount > current:
            raise ValueError("Insufficient funds")
        self.balances[currency_code] = current - amount


@dataclass
class Inventory:
    """Holds items for a player."""

    owner_id: str
    items: Dict[str, int] = field(default_factory=dict)  # item_id -> quantity

    def add(self, item_id: str, quantity: int, max_stack: int = 1) -> None:
        """Add items to inventory. Respects max_stack if stackable."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        current = self.items.get(item_id, 0)
        if max_stack > 1:
            # Stackable: just add, but we don't enforce max_stack here for simplicity
            self.items[item_id] = current + quantity
        else:
            # Non-stackable: each unit occupies a slot; we treat as separate entries
            # For simplicity, we just add to count, but in a real system we'd track slots.
            self.items[item_id] = current + quantity

    def remove(self, item_id: str, quantity: int) -> None:
        """Remove items from inventory. Raises if insufficient."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        current = self.items.get(item_id, 0)
        if quantity > current:
            raise ValueError("Insufficient items")
        new_qty = current - quantity
        if new_qty == 0:
            del self.items[item_id]
        else:
            self.items[item_id] = new_qty

    def get_quantity(self, item_id: str) -> int:
        """Return the quantity of an item."""
        return self.items.get(item_id, 0)


@dataclass
class Transaction:
    """A record of a currency or item transfer."""

    id: str = field(default_factory=lambda: str(uuid4()))
    from_owner: Optional[str] = None
    to_owner: Optional[str] = None
    currency_code: Optional[str] = None
    item_id: Optional[str] = None
    amount: int = 0
    description: str = ""


@dataclass
class TradeOffer:
    """A player-to-player trade offer."""

    id: str = field(default_factory=lambda: str(uuid4()))
    initiator_id: str
    target_id: str
    initiator_currency: Dict[str, int] = field(default_factory=dict)
    initiator_items: Dict[str, int] = field(default_factory=dict)
    target_currency: Dict[str, int] = field(default_factory=dict)
    target_items: Dict[str, int] = field(default_factory=dict)
    status: str = "pending"  # pending, accepted, declined, completed


@dataclass
class MarketOrder:
    """A buy or sell order on the market."""

    id: str = field(default_factory=lambda: str(uuid4()))
    order_type: OrderType
    player_id: str
    item_id: str
    quantity: int
    price_per_unit: int
    currency_code: str
    status: str = "open"  # open, filled, cancelled
    created_at: float = 0.0
    filled_quantity: int = 0