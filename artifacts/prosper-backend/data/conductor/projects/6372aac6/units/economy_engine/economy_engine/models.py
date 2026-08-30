from dataclasses import dataclass, field
from typing import List, Optional
from enum import Enum

class OrderType(Enum):
    BUY = "buy"
    SELL = "sell"

class OrderStatus(Enum):
    OPEN = "open"
    PARTIAL = "partial"
    FILLED = "filled"
    CANCELLED = "cancelled"

@dataclass
class MarketOrder:
    order_id: str
    player_id: str
    item_id: str
    order_type: OrderType
    quantity: int
    price: float
    status: OrderStatus = OrderStatus.OPEN
    filled_quantity: int = 0
    created_at: float = 0.0
    expires_at: Optional[float] = None

@dataclass
class Trade:
    trade_id: str
    buy_order_id: str
    sell_order_id: str
    item_id: str
    quantity: int
    price: float
    timestamp: float

@dataclass
class Resource:
    resource_id: str
    name: str
    base_value: float
    rarity: float  # 0-1, higher = rarer
    harvest_time: float  # seconds
    yield_amount: int