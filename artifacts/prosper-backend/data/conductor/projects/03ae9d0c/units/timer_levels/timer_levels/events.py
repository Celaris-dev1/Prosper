from typing import Callable, Dict, List, Any


class EventEmitter:
    """Simple synchronous event emitter for internal service events."""

    def __init__(self) -> None:
        self._listeners: Dict[str, List[Callable]] = {}

    def on(self, event: str, callback: Callable) -> None:
        """Register a callback for an event."""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)

    def off(self, event: str, callback: Callable) -> None:
        """Unregister a callback for an event."""
        if event in self._listeners:
            try:
                self._listeners[event].remove(callback)
            except ValueError:
                pass
            if not self._listeners[event]:
                del self._listeners[event]

    def emit(self, event: str, *args: Any, **kwargs: Any) -> None:
        """Emit an event, calling all registered callbacks."""
        for callback in self._listeners.get(event, []):
            callback(*args, **kwargs)