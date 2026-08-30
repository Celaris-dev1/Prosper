"""
Resource harvesting from planetary or asteroid locations.
"""
import random
import time
from typing import Dict, Any, Optional

# Assume persistence_layer provides:
# get_db(), get_player(player_id), add_inventory(player_id, item, qty)
from persistence_layer import get_db, get_player, add_inventory

# Resource node configuration
RESOURCE_NODES = {
    "planet1": {"resource": "ore", "base_yield": 10, "cooldown": 30},
    "asteroid1": {"resource": "crystal", "base_yield": 5, "cooldown": 60},
    "gas_giant1": {"resource": "fuel", "base_yield": 8, "cooldown": 45},
}


class ResourceHarvester:
    """
    Handles harvesting of resources from locations.
    Each location has a cooldown per player to prevent spam.
    """

    def __init__(self):
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        """Create table to track harvest cooldowns."""
        db = get_db()
        db.execute("""
            CREATE TABLE IF NOT EXISTS harvest_cooldowns (
                player_id TEXT NOT NULL,
                location_id TEXT NOT NULL,
                last_harvest REAL NOT NULL,
                PRIMARY KEY (player_id, location_id)
            )
        """)
        db.commit()

    def _check_cooldown(self, player_id: str, location_id: str) -> float:
        """Return remaining cooldown seconds (0 if ready)."""
        db = get_db()
        cur = db.execute(
            "SELECT last_harvest FROM harvest_cooldowns WHERE player_id=? AND location_id=?",
            (player_id, location_id),
        )
        row = cur.fetchone()
        if row is None:
            return 0.0
        elapsed = time.time() - row[0]
        cooldown = RESOURCE_NODES[location_id]["cooldown"]
        remaining = cooldown - elapsed
        return max(0.0, remaining)

    def _set_last_harvest(self, player_id: str, location_id: str) -> None:
        """Update last harvest time."""
        db = get_db()
        db.execute(
            "INSERT OR REPLACE INTO harvest_cooldowns (player_id, location_id, last_harvest) VALUES (?,?,?)",
            (player_id, location_id, time.time()),
        )
        db.commit()

    def harvest(self, player_id: str, location_id: str) -> Dict[str, Any]:
        """
        Attempt to harvest resources from a location.
        Returns a dict with success, item, quantity, remaining cooldown.
        """
        if location_id not in RESOURCE_NODES:
            return {"success": False, "error": "Unknown location"}

        player = get_player(player_id)
        if not player:
            return {"success": False, "error": "Player not found"}

        remaining = self._check_cooldown(player_id, location_id)
        if remaining > 0:
            return {
                "success": False,
                "error": f"Cooldown active, wait {remaining:.0f}s",
                "remaining": remaining,
            }

        node = RESOURCE_NODES[location_id]
        base_yield = node["base_yield"]
        # Randomness ±20%
        quantity = int(base_yield * random.uniform(0.8, 1.2))
        item = node["resource"]

        add_inventory(player_id, item, quantity)
        self._set_last_harvest(player_id, location_id)

        return {
            "success": True,
            "item": item,
            "quantity": quantity,
            "remaining": 0.0,
        }


# Usage example:
# harvester = ResourceHarvester()
# result = harvester.harvest("player123", "asteroid1")
# print(result)