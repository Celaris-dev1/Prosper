"""
Resource harvesting service.
"""
from __future__ import annotations

from typing import Dict, List
from market import MarketService, Resource


class ResourceHarvester:
    """
    Handles player resource harvesting operations.
    """

    def __init__(self, market_service: MarketService) -> None:
        self._market_service = market_service
        self._harvest_log: List[Dict] = []

    def harvest(self, player_id: str, market_id: str, resource_id: str, quantity: int) -> Dict:
        """
        Harvest a quantity of a resource. Reduces market supply and logs the event.
        Returns a dict with the harvested resource info.
        """
        if quantity <= 0:
            raise ValueError("Quantity must be positive")

        market = self._market_service.get_market(market_id)
        if resource_id not in market.resources:
            raise KeyError(f"Resource '{resource_id}' not found in market")

        resource = market.resources[resource_id]
        if resource.supply < quantity:
            raise ValueError(f"Insufficient supply: available {resource.supply}, requested {quantity}")

        # Reduce supply
        self._market_service.adjust_supply(market_id, resource_id, -quantity)

        event = {
            "player_id": player_id,
            "market_id": market_id,
            "resource_id": resource_id,
            "quantity": quantity,
            "timestamp": time.time(),
        }
        self._harvest_log.append(event)
        return event

    def get_harvest_history(self, player_id: str) -> List[Dict]:
        """Return all harvest events for a given player."""
        return [e for e in self._harvest_log if e["player_id"] == player_id]