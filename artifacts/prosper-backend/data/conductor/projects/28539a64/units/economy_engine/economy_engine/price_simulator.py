"""Price simulation engine.

Adjusts market prices based on supply and demand dynamics.
"""

from __future__ import annotations

from typing import Dict
from .models import ResourceType, MarketOrder, OrderType


class PriceSimulator:
    """Simulates price movement for each resource.

    Uses a simple supply/demand model: when buy orders outnumber sell orders,
    price rises; when sell orders dominate, price falls. The magnitude of
    change is proportional to the imbalance.
    """

    def __init__(
        self,
        base_prices: Dict[ResourceType, float] | None = None,
        volatility: float = 0.05,
    ) -> None:
        """Initialize with base prices and volatility factor.

        Args:
            base_prices: Initial price per resource. Defaults to a standard set.
            volatility: Maximum fractional price change per update (0.0 to 1.0).
        """
        if not 0.0 <= volatility <= 1.0:
            raise ValueError("Volatility must be between 0 and 1")
        self._volatility = volatility
        self._prices: Dict[ResourceType, float] = base_prices or {
            ResourceType.WOOD: 10.0,
            ResourceType.IRON: 25.0,
            ResourceType.GOLD: 100.0,
            ResourceType.STONE: 15.0,
            ResourceType.FOOD: 5.0,
        }
        # Validate base prices
        for res, price in self._prices.items():
            if price <= 0:
                raise ValueError(f"Base price for {res} must be positive")

    def get_price(self, resource: ResourceType) -> float:
        """Return the current simulated price for a resource."""
        return self._prices[resource]

    def update_prices(self, open_orders: list[MarketOrder]) -> None:
        """Adjust prices based on current open orders.

        Args:
            open_orders: List of all open orders in the market.
        """
        # Group orders by resource and type
        buy_volume: Dict[ResourceType, int] = {}
        sell_volume: Dict[ResourceType, int] = {}
        for order in open_orders:
            if order.status.value in ("open", "partial"):
                if order.order_type == OrderType.BUY:
                    buy_volume[order.resource_type] = (
                        buy_volume.get(order.resource_type, 0) + order.quantity
                    )
                else:
                    sell_volume[order.resource_type] = (
                        sell_volume.get(order.resource_type, 0) + order.quantity
                    )

        for resource in self._prices:
            buy = buy_volume.get(resource, 0)
            sell = sell_volume.get(resource, 0)
            if buy == 0 and sell == 0:
                continue  # No activity, price unchanged

            # Imbalance ratio: positive if buy > sell, negative if sell > buy
            total = buy + sell
            imbalance = (buy - sell) / total if total > 0 else 0.0

            # Apply volatility-scaled change
            change = imbalance * self._volatility
            new_price = self._prices[resource] * (1 + change)
            # Ensure price stays positive and reasonable
            self._prices[resource] = max(0.01, round(new_price, 2))

    def set_price(self, resource: ResourceType, price: float) -> None:
        """Manually set a price (used for testing or admin)."""
        if price <= 0:
            raise ValueError("Price must be positive")
        self._prices[resource] = round(price, 2)