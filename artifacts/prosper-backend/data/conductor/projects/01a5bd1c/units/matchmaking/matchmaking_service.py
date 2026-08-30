import threading
import uuid
import time
from typing import Dict, Optional, List, Any

class MatchmakingService:
    """In-memory matchmaking service for the MMO prototype."""

    def __init__(self, worlds: Optional[List[str]] = None, capacity_per_world: int = 100):
        self._lock = threading.Lock()
        self._worlds = worlds if worlds else ["world-1", "world-2"]
        self._capacity_per_world = capacity_per_world
        self._world_loads = {world: 0 for world in self._worlds}
        self._requests: Dict[str, Dict[str, Any]] = {}

    def join(self, player_id: str, faction: str, level: int) -> Dict[str, str]:
        """Create a matchmaking request and assign a world."""
        with self._lock:
            # Validate inputs (should be done at API layer, but double-check)
            if not player_id or not isinstance(player_id, str):
                raise ValueError("player_id must be a non-empty string")
            if faction not in ("red", "blue"):
                raise ValueError("faction must be 'red' or 'blue'")
            if not isinstance(level, int) or not 1 <= level <= 100:
                raise ValueError("level must be an integer between 1 and 100")

            # Find a world with capacity
            world_id = self._find_available_world()
            if world_id is None:
                raise RuntimeError("No world available")

            request_id = str(uuid.uuid4())
            self._requests[request_id] = {
                "player_id": player_id,
                "faction": faction,
                "level": level,
                "world_id": world_id,
                "status": "matched",
                "created_at": time.time(),
            }
            self._world_loads[world_id] += 1
            return {"request_id": request_id, "world_id": world_id, "status": "matched"}

    def status(self, request_id: str) -> Optional[Dict[str, Any]]:
        """Get the status of a matchmaking request."""
        with self._lock:
            req = self._requests.get(request_id)
            if req is None:
                return None
            return {
                "request_id": request_id,
                "player_id": req["player_id"],
                "faction": req["faction"],
                "level": req["level"],
                "world_id": req["world_id"],
                "status": req["status"],
            }

    def cancel(self, request_id: str) -> bool:
        """Cancel a pending matchmaking request."""
        with self._lock:
            req = self._requests.get(request_id)
            if req is None or req["status"] != "matched":
                return False
            # Free up capacity
            self._world_loads[req["world_id"]] -= 1
            req["status"] = "cancelled"
            return True

    def _find_available_world(self) -> Optional[str]:
        """Return a world with available capacity, or None."""
        for world, load in self._world_loads.items():
            if load < self._capacity_per_world:
                return world
        return None