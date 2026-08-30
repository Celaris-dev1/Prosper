"""
Player entity representing a connected game client.
"""
import asyncio
import json
from typing import Optional

class Player:
    # Class-level registry for quick lookup (simplified; in production use DB)
    _registry = {}

    def __init__(self, player_id: str, zone_id: str = "zone1"):
        self.id = player_id
        self.zone_id = zone_id
        self.x = 0.0
        self.y = 0.0
        self.vx = 0.0
        self.vy = 0.0
        self.connected = False
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None

    @classmethod
    async def load(cls, player_id: str) -> Optional["Player"]:
        """Load player from persistence layer (simulated here)."""
        # In real implementation, fetch from DB via persistence_layer
        # For now, create a new player object
        player = cls(player_id)
        cls._registry[player_id] = player
        return player

    @classmethod
    def get(cls, player_id: str) -> Optional["Player"]:
        return cls._registry.get(player_id)

    def update_position(self, x: float, y: float):
        """Update position and compute velocity."""
        # Simple velocity calculation (delta from last position)
        # In real implementation, use timestamp
        self.vx = x - self.x
        self.vy = y - self.y
        self.x = x
        self.y = y

    async def send(self, message: dict):
        """Send a JSON message to this player's websocket."""
        if self.websocket and self.connected:
            try:
                await self.websocket.send(json.dumps(message))
            except Exception as e:
                # Connection lost; will be handled by main loop
                pass

    async def send_error(self, error: str):
        await self.send({"type": "error", "error": error})

    def __repr__(self):
        return f"<Player {self.id} at ({self.x},{self.y})>"