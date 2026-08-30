"""Event emitter for food system events."""

class EventEmitter:
    """Simple synchronous event emitter."""
    def __init__(self):
        self._listeners = {}

    def on(self, event, callback):
        """Register a callback for an event."""
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(callback)

    def emit(self, event, *args, **kwargs):
        """Emit an event, calling all registered callbacks."""
        for cb in self._listeners.get(event, []):
            cb(*args, **kwargs)

# Global event bus for the food system
food_events = EventEmitter()