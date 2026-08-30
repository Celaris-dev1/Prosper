"""Data models and persistence interface for the economy engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Protocol
from datetime import datetime, timezone


class ResourceType(str, Enum):
    """Types of resources that can be harvested and traded."""

    WOOD = "wood"
    IRON = "iron"
    GOLD = "gold"
    STONE = "stone"
    FOOD = "food"


class OrderType(str, Enum):
    """Buy or sell order."""

    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    """Lifecycle state of an order."""

    OPEN = "open"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"


@dataclass
class MarketOrder:
    """A single buy or sell order on the market."""

    order_id: str
    player_id: str
    resource_type: ResourceType
    quantity: int
    price: float
    order_type: OrderType
    status: OrderStatus = OrderStatus.OPEN
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    filled_quantity: int = 0

    def __post_init__(self) -> None:
        """Validate order fields."""
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.price <= 0:
            raise ValueError("Price must be positive")
        if self.filled_quantity < 0:
            raise ValueError("Filled quantity cannot be negative")
        if self.filled_quantity > self.quantity:
            raise ValueError("Filled quantity cannot exceed quantity")


@dataclass
class Trade:
    """A completed trade between two players."""

    trade_id: str
    buyer_id: str
    seller_id: str
    resource_type: ResourceType
    quantity: int
    price: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.price <= 0:
            raise ValueError("Price must be positive")


@dataclass
class Inventory:
    """Player's resource holdings."""

    player_id: str
    resources: Dict[ResourceType, int] = field(default_factory=dict)

    def add(self, resource: ResourceType, amount: int) -> None:
        """Add resources to inventory."""
        if amount < 0:
            raise ValueError("Amount cannot be negative")
        self.resources[resource] = self.resources.get(resource, 0) + amount

    def remove(self, resource: ResourceType, amount: int) -> bool:
        """Remove resources if sufficient, returns success."""
        if amount < 0:
            raise ValueError("Amount cannot be negative")
        current = self.resources.get(resource, 0)
        if current < amount:
            return False
        self.resources[resource] = current - amount
        if self.resources[resource] == 0:
            del self.resources[resource]
        return True

    def get(self, resource: ResourceType) -> int:
        """Get current amount of a resource."""
        return self.resources.get(resource, 0)


class Persistence(Protocol):
    """Interface for persistence layer operations used by the economy engine.

    The actual implementation is provided by the persistence_layer unit.
    """

    def save_order(self, order: MarketOrder) -> None:
        """Persist a new order."""
        ...

    def get_order(self, order_id: str) -> Optional[MarketOrder]:
        """Retrieve an order by ID."""
        ...

    def update_order(self, order: MarketOrder) -> None:
        """Update an existing order."""
        ...

    def get_open_orders(
        self,
        resource_type: Optional[ResourceType] = None,
        order_type: Optional[OrderType] = None,
    ) -> List[MarketOrder]:
        """Fetch open orders, optionally filtered."""
        ...

    def save_trade(self, trade: Trade) -> None:
        """Persist a completed trade."""
        ...

    def get_trades(
        self,
        player_id: Optional[str] = None,
        resource_type: Optional[ResourceType] = None,
    ) -> List[Trade]:
        """Fetch trades, optionally filtered."""
        ...

    def get_inventory(self, player_id: str) -> Inventory:
        """Load a player's inventory."""
        ...

    def save_inventory(self, inventory: Inventory) -> None:
        """Persist a player's inventory."""
        ...