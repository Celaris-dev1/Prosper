"""
Market system: manages item prices, supply/demand simulation, and market data.
"""
import sqlite3
import time
import json
from typing import Dict, Optional, Any

# Assume persistence_layer provides get_db() returning a sqlite3.Connection
from persistence_layer import get_db


class MarketSystem:
    """
    Handles market state and price simulation.
    Prices are stored per (system_id, item_id) with supply/demand counters.
    """

    BASE_PRICE = {
        "ore": 100.0,
        "crystal": 250.0,
        "fuel": 50.0,
        "food": 20.0,
        "weapons": 500.0,
        "electronics": 300.0,
    }

    def __init__(self):
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        """Create market tables if they don't exist."""
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS market_prices (
                system_id TEXT NOT NULL,
                item_id TEXT NOT NULL,
                supply REAL NOT NULL DEFAULT 1000,
                demand REAL NOT NULL DEFAULT 1000,
                last_update REAL NOT NULL,
                PRIMARY KEY (system_id, item_id)
            )
        """)
        db.commit()

    def _get_price_row(self, system_id: str, item_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a price row for a system/item."""
        db = get_db()
        cur = db.execute(
            "SELECT supply, demand, last_update FROM market_prices WHERE system_id=? AND item_id=?",
            (system_id, item_id),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return {"supply": row[0], "demand": row[1], "last_update": row[2]}

    def _create_initial_row(self, system_id: str, item_id: str) -> None:
        """Create a default market row for a system/item."""
        db = get_db()
        db.execute(
            "INSERT OR IGNORE INTO market_prices (system_id, item_id, supply, demand, last_update) VALUES (?,?,?,?,?)",
            (system_id, item_id, 1000.0, 1000.0, time.time()),
        )
        db.commit()

    def get_price(self, system_id: str, item_id: str) -> float:
        """
        Return current price for an item in a system.
        Price = base * (1 + (demand - supply) / 2000)
        """
        self._create_initial_row(system_id, item_id)
        row = self._get_price_row(system_id, item_id)
        base = self.BASE_PRICE.get(item_id, 100.0)
        if row is None:
            return base
        supply = row["supply"]
        demand = row["demand"]
        # Clamp the effect to avoid extreme prices
        factor = max(0.1, min(2.0, 1.0 + (demand - supply) / 2000.0))
        return round(base * factor, 2)

    def update_supply(self, system_id: str, item_id: str, delta: float) -> None:
        """Adjust supply (positive adds supply, negative removes)."""
        self._create_initial_row(system_id, item_id)
        db = get_db()
        db.execute(
            "UPDATE market_prices SET supply = supply + ?, last_update = ? WHERE system_id=? AND item_id=?",
            (delta, time.time(), system_id, item_id),
        )
        db.commit()

    def update_demand(self, system_id: str, item_id: str, delta: float) -> None:
        """Adjust demand (positive adds demand, negative removes)."""
        self._create_initial_row(system_id, item_id)
        db = get_db()
        db.execute(
            "UPDATE market_prices SET demand = demand + ?, last_update = ? WHERE system_id=? AND item_id=?",
            (delta, time.time(), system_id, item_id),
        )
        db.commit()

    def simulate_tick(self, system_id: str, item_id: str, elapsed_hours: float = 1.0) -> None:
        """
        Simulate market drift over time.
        Supply and demand slowly return to equilibrium (1000).
        """
        self._create_initial_row(system_id, item_id)
        row = self._get_price_row(system_id, item_id)
        if row is None:
            return
        supply = row["supply"]
        demand = row["demand"]
        # Move toward equilibrium by 10% per hour
        new_supply = supply + (1000 - supply) * 0.1 * elapsed_hours
        new_demand = demand + (1000 - demand) * 0.1 * elapsed_hours
        db = get_db()
        db.execute(
            "UPDATE market_prices SET supply=?, demand=?, last_update=? WHERE system_id=? AND item_id=?",
            (new_supply, new_demand, time.time(), system_id, item_id),
        )
        db.commit()


# Usage example (commented):
# market = MarketSystem()
# price = market.get_price("alpha", "ore")
# market.update_supply("alpha", "ore", -50)  # shortage
# print(market.get_price("alpha", "ore"))