import asyncio
import logging
import time
from typing import Dict, Optional, Set
from .player import Player
from .zone import Zone

logger = logging.getLogger(__name__)

class World:
    """Manages zones, players, and the 20Hz tick loop."""
    TICK_RATE_HZ = 20
    TICK_INTERVAL = 1.0 / TICK_RATE_HZ
    RECONNECT_SLOT_SECONDS = 30.0

    def __init__(self):
        self.zones: Dict[str, Zone] = {}
        self.players: Dict[str, Player] = {}
        self.tick_task: Optional[asyncio.Task] = None
        self._running = False

    def start(self) -> None:
        if not self._running:
            self._running = True
            self.tick_task = asyncio.create_task(self._tick_loop())
            logger.info("World server started")

    async def stop(self) -> None:
        if self._running:
            self._running = False
            if self.tick_task:
                self.tick_task.cancel()
                try:
                    await self.tick_task
                except asyncio.CancelledError:
                    pass
            logger.info("World server stopped")

    async def _tick_loop(self) -> None:
        """Run at 20Hz, update state and broadcast updates."""
        while self._running:
            start = time.monotonic()
            await self._tick()
            elapsed = time.monotonic() - start
            sleep_time = self.TICK_INTERVAL - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

    async def _tick(self) -> None:
        """Actual state update: broadcast positions to each zone."""
        for zone in self.zones.values():
            if not zone.players:
                continue
            # Build update payload for this zone
            players_in_zone = [self.players[pid] for pid in zone.players if pid in self.players]
            if not players_in_zone:
                continue
            update_msg = {
                "type": "update",
                "zone_id": zone.zone_id,
                "players": [p.to_dict() for p in players_in_zone],
                "timestamp": time.time(),
            }
            # Send to all connected players in the zone
            for p in players_in_zone:
                if p.connected:
                    await p.send(update_msg)

    # --- Player management ---
    def add_player(self, player: Player) -> None:
        self.players[player.player_id] = player
        if player.zone_id not in self.zones:
            self.zones[player.zone_id] = Zone(player.zone_id)
        self.zones[player.zone_id].add_player(player.player_id)
        logger.info(f"Player {player.player_id} added to zone {player.zone_id}")

    def remove_player(self, player_id: str) -> None:
        player = self.players.pop(player_id, None)
        if player:
            zone = self.zones.get(player.zone_id)
            if zone:
                zone.remove_player(player_id)
                if not zone.players:
                    # Optionally clean up empty zones
                    del self.zones[player.zone_id]
            logger.info(f"Player {player_id} removed")

    def get_player(self, player_id: str) -> Optional[Player]:
        return self.players.get(player_id)

    def move_player(self, player_id: str, x: float, y: float, z: float) -> None:
        player = self.players.get(player_id)
        if not player:
            return
        player.update_position(x, y, z)

    # --- Reconnection slot management ---
    def hold_slot(self, player_id: str) -> None:
        """Start a timer to remove player after RECONNECT_SLOT_SECONDS if not reconnected."""
        player = self.players.get(player_id)
        if not player:
            return
        # Cancel existing timer if any
        if player.slot_expiry:
            player.slot_expiry.cancel()
        loop = asyncio.get_running_loop()
        player.slot_expiry = loop.call_later(
            self.RECONNECT_SLOT_SECONDS,
            self._expire_slot,
            player_id
        )
        logger.debug(f"Holding slot for {player_id} for {self.RECONNECT_SLOT_SECONDS}s")

    def _expire_slot(self, player_id: str) -> None:
        """Remove player if not reconnected within the hold time."""
        player = self.players.get(player_id)
        if player and not player.connected:
            logger.info(f"Slot expired for {player_id}, removing")
            self.remove_player(player_id)
        elif player:
            # Reconnected, no action
            logger.debug(f"Slot active for {player_id}")

    def cancel_slot_hold(self, player_id: str) -> None:
        player = self.players.get(player_id)
        if player and player.slot_expiry:
            player.slot_expiry.cancel()
            player.slot_expiry = None