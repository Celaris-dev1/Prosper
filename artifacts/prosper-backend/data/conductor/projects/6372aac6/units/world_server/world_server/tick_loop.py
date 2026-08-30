import asyncio
import logging
from typing import Callable, Awaitable

logger = logging.getLogger(__name__)


class TickLoop:
    """Runs an async callback at a fixed rate."""

    def __init__(self, rate_hz: int):
        self.rate_hz = rate_hz
        self.interval = 1.0 / rate_hz
        self._running = False

    async def start(self, callback: Callable[[], Awaitable[None]]) -> None:
        """Start the tick loop. Runs until cancelled."""
        self._running = True
        logger.info(f"Tick loop started at {self.rate_hz} Hz")
        while self._running:
            start = asyncio.get_event_loop().time()
            try:
                await callback()
            except Exception as e:
                logger.exception(f"Tick callback error: {e}")
            elapsed = asyncio.get_event_loop().time() - start
            sleep_time = max(0, self.interval - elapsed)
            await asyncio.sleep(sleep_time)

    def stop(self) -> None:
        self._running = False