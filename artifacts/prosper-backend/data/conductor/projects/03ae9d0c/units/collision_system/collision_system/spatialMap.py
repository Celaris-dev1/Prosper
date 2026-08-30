"""Spatial hash map for O(1) body segment lookup."""

from typing import Dict, List, Tuple


class SpatialMap:
    """A simple spatial hash using a dict keyed by (x, y) coordinates."""

    def __init__(self) -> None:
        self._map: Dict[Tuple[int, int], bool] = {}

    def add(self, segment: Tuple[int, int]) -> None:
        """Add a segment to the map."""
        self._validate_segment(segment)
        self._map[segment] = True

    def remove(self, segment: Tuple[int, int]) -> None:
        """Remove a segment from the map."""
        self._validate_segment(segment)
        self._map.pop(segment, None)

    def contains(self, segment: Tuple[int, int]) -> bool:
        """Check if a segment exists in the map."""
        self._validate_segment(segment)
        return segment in self._map

    def update(self, body: List[Tuple[int, int]]) -> None:
        """Replace the map contents with the given body list."""
        if not isinstance(body, list):
            raise ValueError("body must be a list of tuples")
        new_map: Dict[Tuple[int, int], bool] = {}
        for seg in body:
            self._validate_segment(seg)
            new_map[seg] = True
        self._map = new_map

    def clear(self) -> None:
        """Remove all segments."""
        self._map.clear()

    def _validate_segment(self, segment: Tuple[int, int]) -> None:
        if not isinstance(segment, tuple) or len(segment) != 2:
            raise ValueError("segment must be a tuple of (x, y)")
        if not isinstance(segment[0], int) or not isinstance(segment[1], int):
            raise ValueError("segment coordinates must be integers")