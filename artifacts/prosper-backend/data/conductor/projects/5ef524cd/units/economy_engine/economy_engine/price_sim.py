"""Price simulation engine."""

import random
import time
from typing import Dict, List

from .config import BASE_PRICES, VOLATILITY, PRICE_UPDATE_INTERVAL
from .db import Database

class PriceSimulator:
    """Simulates price fluctuations for market items."""
    
    def __init__(self, db: Database):
        self.db = db
        self.last_update = time.time()
        self._load_prices()
    
    def _load_prices(self) -> None:
        """Load current prices from DB or initialize with base prices."""
        rows = self.db.query("SELECT item_id, price FROM price_history ORDER BY timestamp DESC LIMIT 1")
        if rows:
            self.prices = {row['item_id']: row['price'] for row in rows}
        else:
            self.prices = BASE_PRICES.copy()
            self._persist_prices()
    
    def _persist_prices(self) -> None:
        """Save current prices to history."""
        for item, price in self.prices.items():
            self.db.execute(
                "INSERT INTO price_history (item_id, price) VALUES (?, ?)",
                (item, price)
            )
    
    def update_prices(self) -> None:
        """Apply random walk to prices if enough time has passed."""
        now = time.time()
        if now - self.last_update < PRICE_UPDATE_INTERVAL:
            return
        
        for item in self.prices:
            # Random walk with volatility
            change = random.uniform(-VOLATILITY, VOLATILITY)
            self.prices[item] = max(0.1, self.prices[item] * (1 + change))
        
        self.last_update = now
        self._persist_prices()
    
    def get_price(self, item_id: str) -> float:
        """Get current price for an item."""
        self.update_prices()
        return self.prices.get(item_id, BASE_PRICES.get(item_id, 0.0))
    
    def get_all_prices(self) -> Dict[str, float]:
        """Get current prices for all items."""
        self.update_prices()
        return self.prices.copy()