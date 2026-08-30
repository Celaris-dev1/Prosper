"""
Self-collision detection using a spatial hash for O(1) lookups.
"""


class SpatialMap:
    """A simple spatial hash storing occupied coordinates in a set."""

    def __init__(self):
        self._cells = set()

    def add(self, x, y):
        """Add a coordinate to the map."""
        self._cells.add((x, y))

    def remove(self, x, y):
        """Remove a coordinate from the map (no-op if absent)."""
        self._cells.discard((x, y))

    def contains(self, x, y):
        """Check if a coordinate is present."""
        return (x, y) in self._cells


def check_self_collision(head, body):
    """
    Check if the head overlaps any body segment excluding the head itself.

    Args:
        head (tuple): (x, y) coordinates of the head.
        body (list): List of (x, y) tuples for all snake segments,
                     with the head at index 0.

    Returns:
        bool: True if head is in body[1:], False otherwise.
    """
    # Build a spatial map of the tail segments (all except the head)
    spatial = SpatialMap()
    for seg in body[1:]:
        spatial.add(seg[0], seg[1])

    return spatial.contains(head[0], head[1])