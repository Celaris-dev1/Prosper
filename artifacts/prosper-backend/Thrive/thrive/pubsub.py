"""In-process pub/sub for live event streaming.

Keeps the WebSocket fanout and the Notifier free of any cross-process
coupling. The pubsub is intentionally tiny: one asyncio.Queue per
subscriber, no replay, no persistence (history is replayed from the
durable store on reconnect).

Scale: this stays in-process because the control plane is single-host
by design. If a future deployment needs multi-process fanout, swap
this module for a Redis pubsub channel without touching callers.
"""
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import AsyncIterator


class PubSub:
    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)
        self._lock = asyncio.Lock()

    async def publish(self, topic: str, event: dict) -> None:
        async with self._lock:
            queues = list(self._subs.get(topic, ()))
        for q in queues:
            # never block the publisher; subscribers that are slow just
            # miss this event (history replay catches them up on
            # reconnect).
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass

    async def subscribe(self, topic: str) -> AsyncIterator[dict]:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        async with self._lock:
            self._subs[topic].add(q)
        try:
            while True:
                ev = await q.get()
                yield ev
        finally:
            async with self._lock:
                self._subs[topic].discard(q)
                if not self._subs[topic]:
                    self._subs.pop(topic, None)
