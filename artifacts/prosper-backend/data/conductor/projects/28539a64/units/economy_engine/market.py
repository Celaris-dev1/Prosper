"""
Market system, resource management, and price simulation.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Resource:
    """A tradable resource with supply/demand dynamics."""
    id: str
    name: str
    base_price: float
    supply: int = 0
    demand: int = 0
    volatility: float = 0.1

    def __post_init__(self) -> None:
        if self.base_price <= 0:
            raise ValueError("base_price must be positive")
        if self.volatility < 0 or self.volatility > 1:
            raise ValueError("volatility must be between 0 and 1")
        if self.supply < 0 or self.demand < 0:
            raise ValueError("supply and demand must be non-negative")


@dataclass
class Market:
    """A market containing multiple resources."""
    id: str
    name: str
    resources: Dict[str, Resource] = field(default_factory=dict)
    price_history: Dict[str, List[float]] = field(default_factory=dict)


class PriceSimulator:
    """
    Simulates price changes based on supply and demand.
    Price adjusts proportionally to the imbalance, scaled by volatility.
    """

    @staticmethod
    def simulate(market: Market, time_step: float = 1.0) -> None:
        for resource in market.resources.values():
            old_price = resource.base_price
            imbalance = (resource.demand - resource.supply) / max(resource.supply + resource.demand, 1)
            delta = old_price * resource.volatility * imbalance * time_step
            new_price = max(0.01, old_price + delta)
            resource.base_price = new_price
            market.price_history.setdefault(resource.id, []).append(new_price)


class MarketService:
    """High-level service for managing markets and resources."""

    def __init__(self) -> None:
        self._markets: Dict[str, Market] = {}
        self._lock = threading.RLock()

    def create_market(self, market_id: str, name: str) -> Market:
        with self._lock:
            if market_id in self._markets:
                raise ValueError(f"Market '{market_id}' already exists")
            market = Market(id=market_id, name=name)
            self._markets[market_id] = market
            return market

    def get_market(self, market_id: str) -> Market:
        with self._lock:
            if market_id not in self._markets:
                raise KeyError(f"Market '{market_id}' not found")
            return self._markets[market_id]

    def add_resource(self, market_id: str, resource: Resource) -> None:
        with self._lock:
            market = self.get_market(market_id)
            if resource.id in market.resources:
                raise ValueError(f"Resource '{resource.id}' already exists in market")
            market.resources[resource.id] = resource
            market.price_history[resource.id] = [resource.base_price]

    def get_price(self, market_id: str, resource_id: str) -> float:
        with self._lock:
            market = self.get_market(market_id)
            if resource_id not in market.resources:
                raise KeyError(f"Resource '{resource_id}' not found in market")
            return market.resources[resource_id].base_price

    def adjust_supply(self, market_id: str, resource_id: str, delta: int) -> None:
        with self._lock:
            market = self.get_market(market_id)
            if resource_id not in market.resources:
                raise KeyError(f"Resource '{resource_id}' not found in market")
            resource = market.resources[resource_id]
            new_supply = resource.supply + delta
            if new_supply < 0:
                raise ValueError("Supply cannot become negative")
            resource.supply = new_supply

    def adjust_demand(self, market_id: str, resource_id: str, delta: int) -> None:
        with self._lock:
            market = self.get_market(market_id)
            if resource_id not in market.resources:
                raise KeyError(f"Resource '{resource_id}' not found in market")
            resource = market.resources[resource_id]
            new_demand = resource.demand + delta
            if new_demand < 0:
                raise ValueError("Demand cannot become negative")
            resource.demand = new_demand

    def simulate_prices(self, market_id: str, time_step: float = 1.0) -> None:
        with self._lock:
            market = self.get_market(market_id)
            PriceSimulator.simulate(market, time_step)

    def list_markets(self) -> List[str]:
        with self._lock:
            return list(self._markets.keys())