"""20Hz game tick loop."""
import asyncio
import time
from typing import Callable, Optional
from .game_state import GameState


class TickLoop:
    """Runs the game loop at a fixed rate."""
    def __init__(self, game_state: GameState, tick_rate: float = 20.0):
        self.game_state = game_state
        self.tick_rate = tick_rate
        self.tick_interval = 1.0 / tick_rate
        self.running = False
        self._task: Optional[asyncio.Task] = None
        self.on_tick: Optional[Callable[[float], None]] = None

    async def start(self):
        """Start the loop."""
        if self.running:
            return
        self.running = True
        self._task = asyncio.create_task(self._run())

    async def stop(self):
        """Stop the loop."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _run(self):
        """Main loop."""
        next_tick = time.monotonic()
        while self.running:
            now = time.monotonic()
            dt = now - next_tick + self.tick_interval
            if dt < 0:
                dt = 0
            self.game_state.update(dt)
            if self.on_tick:
                self.on_tick(dt)
            next_tick += self.tick_interval
            sleep_time = next_tick - time.monotonic()
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
            else:
                # We're behind; skip to next tick
                next_tick = time.monotonic() + self.tick_interval