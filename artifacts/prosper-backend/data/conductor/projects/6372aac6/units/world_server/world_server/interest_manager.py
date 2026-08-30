import asyncio
from typing import Dict, Set, Optional
from .config import Config

class InterestManager:
    """
    Manages interest subscriptions for each session.
    A session can subscribe to entities (e.g., other players, objects) to receive updates.
    """
    def __init__(self):
        self.subscriptions: Dict[str, Set[str]] = {}  # session_id -> set of entity_ids
        self.entity_observers: Dict[str, Set[str]] = {}  # entity_id -> set of session_ids
        self.lock = asyncio.Lock()

    async def subscribe(self, session_id: str, entity_id: str) -> None:
        async with self.lock:
            if session_id not in self.subscriptions:
                self.subscriptions[session_id] = set()
            self.subscriptions[session_id].add(entity_id)
            if entity_id not in self.entity_observers:
                self.entity_observers[entity_id] = set()
            self.entity_observers[entity_id].add(session_id)

    async def unsubscribe(self, session_id: str, entity_id: str) -> None:
        async with self.lock:
            if session_id in self.subscriptions:
                self.subscriptions[session_id].discard(entity_id)
                if not self.subscriptions[session_id]:
                    del self.subscriptions[session_id]
            if entity_id in self.entity_observers:
                self.entity_observers[entity_id].discard(session_id)
                if not self.entity_observers[entity_id]:
                    del self.entity_observers[entity_id]

    async def unsubscribe_all(self, session_id: str) -> None:
        async with self.lock:
            if session_id in self.subscriptions:
                for entity_id in self.subscriptions[session_id]:
                    if entity_id in self.entity_observers:
                        self.entity_observers[entity_id].discard(session_id)
                        if not self.entity_observers[entity_id]:
                            del self.entity_observers[entity_id]
                del self.subscriptions[session_id]

    async def get_subscriptions(self, session_id: str) -> Set[str]:
        async with self.lock:
            return set(self.subscriptions.get(session_id, set()))

    async def get_observers(self, entity_id: str) -> Set[str]:
        async with self.lock:
            return set(self.entity_observers.get(entity_id, set()))

    async def get_all_entities_for_session(self, session_id: str) -> Set[str]:
        return await self.get_subscriptions(session_id)