from typing import Dict, Optional
from .models import Resource
import time

class ResourceHarvester:
    def __init__(self, db=None):
        self.db = db
        self.harvesting: Dict[str, Dict[str, float]] = {}  # player_id -> {resource_id: start_time}

    def start_harvest(self, player_id: str, resource: Resource) -> bool:
        if player_id in self.harvesting and resource.resource_id in self.harvesting[player_id]:
            return False  # already harvesting
        self.harvesting.setdefault(player_id, {})[resource.resource_id] = time.time()
        return True

    def complete_harvest(self, player_id: str, resource: Resource) -> Optional[int]:
        if player_id not in self.harvesting or resource.resource_id not in self.harvesting[player_id]:
            return None
        start_time = self.harvesting[player_id][resource.resource_id]
        elapsed = time.time() - start_time
        if elapsed < resource.harvest_time:
            return None  # not done yet
        # Remove from harvesting
        del self.harvesting[player_id][resource.resource_id]
        if not self.harvesting[player_id]:
            del self.harvesting[player_id]
        # Yield amount, maybe with rarity factor
        yield_amount = resource.yield_amount
        # Could add randomness based on rarity
        return yield_amount