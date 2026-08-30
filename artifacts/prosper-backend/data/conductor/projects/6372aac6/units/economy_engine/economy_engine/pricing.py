"""
Dynamic price simulation based on supply/demand and recent trade activity.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Dict, Optional

from .models import Database, OrderType, Resource


class PriceSimulator:
    def __init__(self, db: Database, lookback_minutes: int = 60) -> None:
        self._db = db
        self._lookback = timedelta(minutes=lookback_minutes)

    def get_current_price(self, resource_id: str) -> float:
        """Return the current simulated price for a resource."""
        resource = self._db.get_resource(resource_id)
        if resource is None:
            raise ValueError(f"Resource {resource_id} not found")
        return self._compute_price(resource)

    def update_prices(self) -> None:
        """
        Called periodically to adjust prices based on market conditions.
        In a real system this would persist price history; here we compute on demand.
        """
        # No-op in this simple implementation; prices are computed dynamically.
        pass

    def _compute_price(self, resource: Resource) -> float:
        """
        Compute price as base_price adjusted by:
        - Recent trade volume (higher volume -> slight increase)
        - Order book imbalance (more buys -> increase, more sells -> decrease)
        """
        now = datetime.now(timezone.utc)
        cutoff = now - self._lookback

        # Recent trades
        trades = self._db.list_trades(resource_id=resource.id)
        recent_trades = [t for t in trades if t.timestamp >= cutoff]
        trade_volume = sum(t.quantity for t in recent_trades)
        avg_trade_price = sum(t.price * t.quantity for t in recent_trades) / trade_volume if trade_volume > 0 else resource.base_price

        # Order book imbalance
        orders = self._db.list_orders(resource_id=resource.id)
        open_orders = [o for o in orders if o.status.value == "open"]
        buy_volume = sum(o.quantity for o in open_orders if o.order_type == OrderType.BUY)
        sell_volume = sum(o.quantity for o in open_orders if o.order_type == OrderType.SELL)
        imbalance = (buy_volume - sell_volume) / (buy_volume + sell_volume) if (buy_volume + sell_volume) > 0 else 0.0

        # Price adjustment factors
        volume_factor = 1.0 + (trade_volume / 1000.0)  # small positive effect
        imbalance_factor = 1.0 + (imbalance * 0.1)  # ±10% effect

        # Blend base price with recent trade price
        if trade_volume > 0:
            base_component = resource.base_price * 0.7
            trade_component = avg_trade_price * 0.3
            blended = base_component + trade_component
        else:
            blended = resource.base_price

        price = blended * volume_factor * imbalance_factor
        # Ensure price stays positive and within a reasonable range
        price = max(0.01, min(price, resource.base_price * 10.0))
        return round(price, 2)