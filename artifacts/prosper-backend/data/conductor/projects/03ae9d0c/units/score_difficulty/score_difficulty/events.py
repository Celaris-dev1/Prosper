"""Event system for score and difficulty changes."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List


@dataclass(frozen=True)
class DifficultyChangeEvent:
    """Event emitted when difficulty parameters change."""
    old_level: int
    new_level: int
    old_speed_multiplier: float
    new_speed_multiplier: float
    reason: str  # e.g., "food", "time", "reset"


class EventEmitter:
    """Minimal synchronous event emitter."""

    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable[[Any], None]]] = {}

    def subscribe(self, event_name: str, callback: Callable[[Any], None]) -> None:
        """Register a callback for an event."""
        if event_name not in self._listeners:
            self._listeners[event_name] = []
        self._listeners[event_name].append(callback)

    def unsubscribe(self, event_name: str, callback: Callable[[Any], None]) -> None:
        """Remove a callback for an event."""
        if event_name in self._listeners:
            self._listeners[event_name] = [
                cb for cb in self._listeners[event_name] if cb != callback
            ]

    def emit(self, event_name: str, payload: Any = None) -> None:
        """Emit an event to all subscribed callbacks."""
        for callback in self._listeners.get(event_name, []):
            callback(payload)