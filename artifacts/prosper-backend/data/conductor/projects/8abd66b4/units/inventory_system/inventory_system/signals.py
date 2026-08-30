python
"""
Signal definitions for inventory events.
Uses a simple observer pattern to avoid external dependencies.
"""

class Signal:
    def __init__(self):
        self._listeners = []

    def connect(self, callback):
        self._listeners.append(callback)

    def disconnect(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def emit(self, *args, **kwargs):
        for listener in self._listeners:
            listener(*args, **kwargs)


# Global signals instance (could be injected for testability)
class InventorySignals:
    def __init__(self):
        self.item_added = Signal()
        self.item_removed = Signal()
        self.item_equipped = Signal()
        self.item_unequipped = Signal()
        self.inventory_full = Signal()
        self.inventory_loaded = Signal()
        self.inventory_saved = Signal()

# Singleton instance
signals = InventorySignals()