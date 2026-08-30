from typing import Dict, List, Optional
from .models import MarketOrder, OrderType, OrderStatus, Trade, Resource
import time
import uuid
import random

class Market:
    def __init__(self, db=None):
        self.db = db  # persistence layer interface
        self.orders: Dict[str, MarketOrder] = {}
        self.trades: List[Trade] = []
        self.price_history: Dict[str, List[float]] = {}
        self.resources: Dict[str, Resource] = {}

    def register_resource(self, resource: Resource):
        self.resources[resource.resource_id] = resource
        self.price_history[resource.resource_id] = [resource.base_value]

    def place_order(self, player_id: str, item_id: str, order_type: OrderType, quantity: int, price: float) -> MarketOrder:
        # Validate inputs
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if price <= 0:
            raise ValueError("Price must be positive")
        if item_id not in self.resources:
            raise ValueError("Unknown item")
        order = MarketOrder(
            order_id=str(uuid.uuid4()),
            player_id=player_id,
            item_id=item_id,
            order_type=order_type,
            quantity=quantity,
            price=price,
            created_at=time.time()
        )
        self.orders[order.order_id] = order
        self._match_orders(item_id)
        return order

    def cancel_order(self, order_id: str, player_id: str) -> bool:
        order = self.orders.get(order_id)
        if not order or order.player_id != player_id:
            return False
        if order.status in (OrderStatus.FILLED, OrderStatus.CANCELLED):
            return False
        order.status = OrderStatus.CANCELLED
        return True

    def _match_orders(self, item_id: str):
        # Get open buy and sell orders for item
        buys = [o for o in self.orders.values() if o.item_id == item_id and o.order_type == OrderType.BUY and o.status in (OrderStatus.OPEN, OrderStatus.PARTIAL)]
        sells = [o for o in self.orders.values() if o.item_id == item_id and o.order_type == OrderType.SELL and o.status in (OrderStatus.OPEN, OrderStatus.PARTIAL)]
        # Sort buys descending by price, sells ascending by price
        buys.sort(key=lambda o: -o.price)
        sells.sort(key=lambda o: o.price)
        i, j = 0, 0
        while i < len(buys) and j < len(sells):
            buy = buys[i]
            sell = sells[j]
            if buy.price >= sell.price:
                # Execute trade
                trade_qty = min(buy.quantity - buy.filled_quantity, sell.quantity - sell.filled_quantity)
                trade_price = sell.price  # or average? We'll use sell price
                trade = Trade(
                    trade_id=str(uuid.uuid4()),
                    buy_order_id=buy.order_id,
                    sell_order_id=sell.order_id,
                    item_id=item_id,
                    quantity=trade_qty,
                    price=trade_price,
                    timestamp=time.time()
                )
                self.trades.append(trade)
                buy.filled_quantity += trade_qty
                sell.filled_quantity += trade_qty
                if buy.filled_quantity == buy.quantity:
                    buy.status = OrderStatus.FILLED
                else:
                    buy.status = OrderStatus.PARTIAL
                if sell.filled_quantity == sell.quantity:
                    sell.status = OrderStatus.FILLED
                else:
                    sell.status = OrderStatus.PARTIAL
                # Update price history
                self.price_history[item_id].append(trade_price)
                # Move to next if filled
                if buy.status == OrderStatus.FILLED:
                    i += 1
                if sell.status == OrderStatus.FILLED:
                    j += 1
            else:
                break

    def get_market_price(self, item_id: str) -> float:
        if item_id not in self.price_history or not self.price_history[item_id]:
            return 0.0
        return self.price_history[item_id][-1]

    def simulate_price(self, item_id: str, steps: int = 10) -> List[float]:
        # Simple random walk simulation
        if item_id not in self.resources:
            raise ValueError("Unknown item")
        base = self.get_market_price(item_id)
        if base == 0:
            base = self.resources[item_id].base_value
        prices = [base]
        for _ in range(steps):
            change = random.uniform(-0.05, 0.05)  # 5% max change
            new_price = max(0.01, prices[-1] * (1 + change))
            prices.append(new_price)
        return prices