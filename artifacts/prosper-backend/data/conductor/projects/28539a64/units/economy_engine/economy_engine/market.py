"""
Market system: order book, price simulation, and trade execution.
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import random
import uuid

from . import Database

# --- Pydantic models for API requests/responses ---
from pydantic import BaseModel, Field, validator

class OrderCreate(BaseModel):
    item_id: str = Field(..., min_length=1, max_length=64)
    side: str = Field(..., regex="^(buy|sell)$")
    quantity: int = Field(..., gt=0, le=100000)
    price: float = Field(..., gt=0, le=1_000_000)

    @validator("side")
    def validate_side(cls, v):
        if v not in ("buy", "sell"):
            raise ValueError("side must be 'buy' or 'sell'")
        return v

class Order(BaseModel):
    id: str
    player_id: str
    item_id: str
    side: str
    quantity: int
    price: float
    created_at: datetime
    status: str = "open"  # open, filled, cancelled

class TradeRequest(BaseModel):
    order_id: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., gt=0, le=100000)

class TradeResult(BaseModel):
    trade_id: str
    buyer_id: str
    seller_id: str
    item_id: str
    quantity: int
    price: float
    executed_at: datetime

class PriceInfo(BaseModel):
    item_id: str
    current_price: float
    trend: str  # up, down, stable
    volume_24h: int

# --- Market engine ---
class Market:
    """Handles order book, price simulation, and trade matching."""

    def __init__(self, db: Database):
        self.db = db
        self._price_history: Dict[str, List[float]] = {}
        self._volume_24h: Dict[str, int] = {}
        self._last_simulation: datetime = datetime.utcnow()

    def _get_order_key(self, order_id: str) -> str:
        return f"order:{order_id}"

    def _get_price_key(self, item_id: str) -> str:
        return f"price:{item_id}"

    def _get_volume_key(self, item_id: str) -> str:
        return f"volume:{item_id}"

    def _simulate_prices(self) -> None:
        """Update prices based on supply/demand and random walk."""
        now = datetime.utcnow()
        elapsed = (now - self._last_simulation).total_seconds()
        if elapsed < 60:  # simulate at most once per minute
            return
        self._last_simulation = now

        # Get all items that have orders
        orders = self.db.query("order:")
        items = set(o["item_id"] for o in orders if o["status"] == "open")

        for item_id in items:
            # Compute net demand (buy quantity - sell quantity)
            buy_qty = sum(o["quantity"] for o in orders if o["item_id"] == item_id and o["side"] == "buy" and o["status"] == "open")
            sell_qty = sum(o["quantity"] for o in orders if o["item_id"] == item_id and o["side"] == "sell" and o["status"] == "open")
            net = buy_qty - sell_qty

            # Random walk with drift based on net demand
            current_price = self.db.get(self._get_price_key(item_id)) or 100.0
            drift = 0.001 * net  # positive net -> price up
            noise = random.uniform(-0.005, 0.005)
            new_price = max(0.01, current_price * (1 + drift + noise))
            self.db.set(self._get_price_key(item_id), new_price)

            # Update history
            history = self._price_history.setdefault(item_id, [])
            history.append(new_price)
            if len(history) > 24 * 60:  # keep 24h of minute data
                history.pop(0)

            # Update volume (simulate some trades)
            volume = self.db.get(self._get_volume_key(item_id)) or 0
            volume += random.randint(0, 10)
            self.db.set(self._get_volume_key(item_id), volume)

    def create_order(self, player_id: str, order_data: OrderCreate) -> Order:
        """Place a new buy/sell order."""
        order_id = str(uuid.uuid4())
        order = Order(
            id=order_id,
            player_id=player_id,
            item_id=order_data.item_id,
            side=order_data.side,
            quantity=order_data.quantity,
            price=order_data.price,
            created_at=datetime.utcnow(),
        )
        self.db.set(self._get_order_key(order_id), order.dict())
        self._simulate_prices()
        return order

    def list_orders(self, item_id: Optional[str] = None, side: Optional[str] = None) -> List[Order]:
        """List open orders, optionally filtered."""
        orders = self.db.query("order:")
        result = []
        for o in orders:
            if o["status"] != "open":
                continue
            if item_id and o["item_id"] != item_id:
                continue
            if side and o["side"] != side:
                continue
            result.append(Order(**o))
        return result

    def execute_trade(self, player_id: str, trade_req: TradeRequest) -> TradeResult:
        """Execute a trade against an existing order."""
        order = self.db.get(self._get_order_key(trade_req.order_id))
        if not order:
            raise ValueError("Order not found")
        if order["status"] != "open":
            raise ValueError("Order is not open")
        if order["quantity"] < trade_req.quantity:
            raise ValueError("Insufficient quantity in order")

        # Determine buyer and seller
        if order["side"] == "sell":
            seller_id = order["player_id"]
            buyer_id = player_id
        else:
            buyer_id = order["player_id"]
            seller_id = player_id

        # Execute trade at order price
        trade = TradeResult(
            trade_id=str(uuid.uuid4()),
            buyer_id=buyer_id,
            seller_id=seller_id,
            item_id=order["item_id"],
            quantity=trade_req.quantity,
            price=order["price"],
            executed_at=datetime.utcnow(),
        )

        # Update order quantity and status
        order["quantity"] -= trade_req.quantity
        if order["quantity"] == 0:
            order["status"] = "filled"
        self.db.set(self._get_order_key(order["id"]), order)

        # Update volume
        volume_key = self._get_volume_key(order["item_id"])
        volume = self.db.get(volume_key) or 0
        self.db.set(volume_key, volume + trade_req.quantity)

        # Simulate price update
        self._simulate_prices()

        return trade

    def get_prices(self) -> List[PriceInfo]:
        """Return current prices for all items with activity."""
        self._simulate_prices()
        items = set()
        orders = self.db.query("order:")
        for o in orders:
            items.add(o["item_id"])
        # Also include items with price history
        items.update(self._price_history.keys())

        result = []
        for item_id in items:
            price = self.db.get(self._get_price_key(item_id)) or 100.0
            history = self._price_history.get(item_id, [])
            if len(history) >= 2:
                trend = "up" if history[-1] > history[-2] else ("down" if history[-1] < history[-2] else "stable")
            else:
                trend = "stable"
            volume = self.db.get(self._get_volume_key(item_id)) or 0
            result.append(PriceInfo(
                item_id=item_id,
                current_price=price,
                trend=trend,
                volume_24h=volume,
            ))
        return result

    def cancel_order(self, player_id: str, order_id: str) -> bool:
        """Cancel an open order (only by owner)."""
        order = self.db.get(self._get_order_key(order_id))
        if not order:
            raise ValueError("Order not found")
        if order["player_id"] != player_id:
            raise PermissionError("Not your order")
        if order["status"] != "open":
            raise ValueError("Order is not open")
        order["status"] = "cancelled"
        self.db.set(self._get_order_key(order_id), order)
        return True