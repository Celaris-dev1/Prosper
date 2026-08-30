"""
Tick loop and reconnection manager for the world server.
"""
import asyncio
import time
from typing import Dict, Optional

class TickLoop:
    """Runs the world update at a fixed rate (20Hz)."""
    def __init__(self, world, tick_rate: float = 20.0):
        self.world = world
        self.tick_rate = tick_rate
        self.interval = 1.0 / tick_rate
        self._task: Optional[asyncio.Task] = None
        self._running = False

    async def start(self):
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self):
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self):
        while self._running:
            start = time.monotonic()
            self.world.update(self.interval)
            self.world.broadcast_state()
            self.world.cleanup_expired_slots()
            elapsed = time.monotonic() - start
            sleep_time = self.interval - elapsed
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)

class ReconnectionManager:
    """Manages reconnection slots for disconnected players."""
    def __init__(self, world, hold_seconds: float = 30.0):
        self.world = world
        self.hold_seconds = hold_seconds

    def hold(self, player_id: str):
        self.world.hold_reconnection_slot(player_id, self.hold_seconds)

    def release(self, player_id: str):
        self.world.release_reconnection_slot(player_id)

    def can_reconnect(self, player_id: str) -> bool:
        return self.world.can_reconnect(player_id)