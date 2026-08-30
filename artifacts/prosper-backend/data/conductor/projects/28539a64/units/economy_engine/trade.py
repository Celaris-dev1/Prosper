"""
Player-driven trade system.
"""
from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional
from market import MarketService


class TradeType(Enum):
    BUY = "buy"
    SELL = "sell"


class TradeStatus(Enum):
    OPEN = "open"
    MATCHED = "matched"
    CLOSED = "closed"


@dataclass
class TradeOffer:
    """A buy or sell offer."""
    id: str
    player_id: str
    market_id: str
    resource_id: str
    quantity: int
    price: float
    trade_type: TradeType
    status: TradeStatus = TradeStatus.OPEN
    created_at: float = field(default_factory=time.time)

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("Quantity must be positive")
        if self.price <= 0:
            raise ValueError("Price must be positive")


class TradeService:
    """
    Manages trade offers and matches them.
    """

    def __init__(self, market_service: MarketService) -> None:
        self._market_service = market_service
        self._offers: Dict[str, TradeOffer] = {}
        self._lock = threading.RLock()

    def create_offer(
        self,
        player_id: str,
        market_id: str,
        resource_id: str,
        quantity: int,
        price: float,
        trade_type: TradeType,
    ) -> TradeOffer:
        """Create a new trade offer and attempt to match it."""
        with self._lock:
            # Validate market and resource exist
            market = self._market_service.get_market(market_id)
            if resource_id not in market.resources:
                raise KeyError(f"Resource '{resource_id}' not found in market")

            offer = TradeOffer(
                id=str(uuid.uuid4()),
                player_id=player_id,
                market_id=market_id,
                resource_id=resource_id,
                quantity=quantity,
                price=price,
                trade_type=trade_type,
            )
            self._offers[offer.id] = offer
            self._match_offer(offer)
            return offer

    def cancel_offer(self, offer_id: str, player_id: str) -> None:
        """Cancel an open offer if it belongs to the player."""
        with self._lock:
            offer = self._offers.get(offer_id)
            if not offer:
                raise KeyError(f"Offer '{offer_id}' not found")
            if offer.player_id != player_id:
                raise PermissionError("Cannot cancel another player's offer")
            if offer.status != TradeStatus.OPEN:
                raise ValueError("Only open offers can be cancelled")
            offer.status = TradeStatus.CLOSED

    def get_offer(self, offer_id: str) -> Optional[TradeOffer]:
        with self._lock:
            return self._offers.get(offer_id)

    def list_open_offers(self, market_id: str, resource_id: str) -> List[TradeOffer]:
        with self._lock:
            return [
                offer
                for offer in self._offers.values()
                if offer.market_id == market_id
                and offer.resource_id == resource_id
                and offer.status == TradeStatus.OPEN
            ]

    def _match_offer(self, new_offer: TradeOffer) -> None:
        """Try to match a new offer with existing opposite offers."""
        with self._lock:
            opposite_type = TradeType.SELL if new_offer.trade_type == TradeType.BUY else TradeType.BUY
            candidates = [
                offer
                for offer in self._offers.values()
                if offer.market_id == new_offer.market_id
                and offer.resource_id == new_offer.resource_id
                and offer.trade_type == opposite_type
                and offer.status == TradeStatus.OPEN
                and offer.player_id != new_offer.player_id
            ]

            # For buy offers, we want the lowest sell price <= buy price
            # For sell offers, we want the highest buy price >= sell price
            if new_offer.trade_type == TradeType.BUY:
                candidates.sort(key=lambda o: o.price)
                for candidate in candidates:
                    if candidate.price <= new_offer.price:
                        self._execute_trade(new_offer, candidate)
                        break
            else:
                candidates.sort(key=lambda o: o.price, reverse=True)
                for candidate in candidates:
                    if candidate.price >= new_offer.price:
                        self._execute_trade(new_offer, candidate)
                        break

    def _execute_trade(self, buy_offer: TradeOffer, sell_offer: TradeOffer) -> None:
        """Execute a matched trade, adjusting supply/demand and closing offers."""
        with self._lock:
            trade_qty = min(buy_offer.quantity, sell_offer.quantity)
            trade_price = sell_offer.price  # Use sell price as agreed

            # Update market supply/demand
            self._market_service.adjust_supply(buy_offer.market_id, buy_offer.resource_id, -trade_qty)
            self._market_service.adjust_demand(buy_offer.market_id, buy_offer.resource_id, trade_qty)

            # Update offer quantities and statuses
            buy_offer.quantity -= trade_qty
            sell_offer.quantity -= trade_qty
            if buy_offer.quantity == 0:
                buy_offer.status = TradeStatus.MATCHED
            if sell_offer.quantity == 0:
                sell_offer.status = TradeStatus.MATCHED

            # Log trade (in a real system, this would persist to a ledger)
            # For now, we just print or store in a list
            # (omitted for brevity)