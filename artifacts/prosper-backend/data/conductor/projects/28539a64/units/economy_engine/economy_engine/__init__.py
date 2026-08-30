"""
Economy Engine package.
Provides market, resource harvesting, and player-driven trade services.
"""

from typing import Any, Dict, List, Optional
import json

# Assume persistence_layer provides a generic key-value store client.
# We wrap it to provide a consistent interface for this unit.
class Database:
    """Thin wrapper around the persistence layer's storage API."""

    def __init__(self, connection_string: str):
        # In production, this would initialize a real client.
        # For now, we simulate with an in-memory dict.
        self._store: Dict[str, Any] = {}
        self._connection_string = connection_string

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a value by key."""
        return self._store.get(key)

    def set(self, key: str, value: Any) -> None:
        """Store a value by key."""
        self._store[key] = value

    def delete(self, key: str) -> None:
        """Remove a key."""
        self._store.pop(key, None)

    def query(self, prefix: str) -> List[Any]:
        """Return all values whose keys start with the given prefix."""
        return [v for k, v in self._store.items() if k.startswith(prefix)]

    def close(self) -> None:
        """Close the underlying connection."""
        pass

# Re-export for convenience
__all__ = ["Database"]