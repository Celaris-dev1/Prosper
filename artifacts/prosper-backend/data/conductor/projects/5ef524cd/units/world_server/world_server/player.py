import asyncio
import json
import logging
import time
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

class Player:
    """Represents a connected player in the world."""
    def __init__(self, player_id: str, name: str, zone_id: str, x: float, y: float, z: float):
        self.player_id = player_id
        self.name = name
        self.zone_id = zone_id
        self.x = x
        self.y = y
        self.z = z
        self.connection: Optional[Any] = None  # WebSocket connection
        self.connected = False
        self.last_update = time.time()
        self.slot_expiry: Optional[asyncio.TimerHandle] = None  # for reconnection hold

    def to_dict(self) -> Dict[str, Any]:
        return {
            "player_id": self.player_id,
            "name": self.name,
            "zone_id": self.zone_id,
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "connected": self.connected,
        }

    async def send(self, message: Dict[str, Any]) -> None:
        """Send a JSON message to the player's connection."""
        if self.connection and self.connected:
            try:
                await self.connection.send(json.dumps(message))
            except Exception as e:
                logger.error(f"Failed to send to {self.player_id}: {e}")

    def update_position(self, x: float, y: float, z: float) -> None:
        self.x = x
        self.y = y
        self.z = z
        self.last_update = time.time()