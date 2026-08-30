"""
Simple event bus for cross-system communication.
"""

from typing import Callable, Dict, List, Any
import threading


class EventBus:
    """Thread-safe event bus with subscribe, unsubscribe, emit, and clear."""

    def __init__(self) -> None:
        self._handlers: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()

    def subscribe(self, event_name: str, handler: Callable) -> None:
        """Register a handler for an event."""
        self._validate_event_name(event_name)
        if not callable(handler):
            raise TypeError("handler must be callable")
        with self._lock:
            if event_name not in self._handlers:
                self._handlers[event_name] = []
            self._handlers[event_name].append(handler)

    def unsubscribe(self, event_name: str, handler: Callable) -> None:
        """Remove a handler from an event."""
        self._validate_event_name(event_name)
        with self._lock:
            if event_name in self._handlers:
                try:
                    self._handlers[event_name].remove(handler)
                except ValueError:
                    pass  # handler not found, ignore

    def emit(self, event_name: str, *args: Any, **kwargs: Any) -> None:
        """Emit an event, calling all registered handlers."""
        self._validate_event_name(event_name)
        with self._lock:
            handlers = list(self._handlers.get(event_name, []))
        for handler in handlers:
            handler(*args, **kwargs)

    def clear(self, event_name: str = None) -> None:
        """Remove all handlers for an event, or all events if no name given."""
        with self._lock:
            if event_name is None:
                self._handlers.clear()
            else:
                self._validate_event_name(event_name)
                self._handlers.pop(event_name, None)

    @staticmethod
    def _validate_event_name(event_name: str) -> None:
        if not isinstance(event_name, str) or not event_name:
            raise ValueError("Event name must be a non-empty string")


# Default singleton instance
event_bus = EventBus()