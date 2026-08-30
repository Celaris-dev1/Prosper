"""Self-collision detection.

Checks if the head position overlaps with any body segment.
Uses a spatial map for O(1) lookup.
"""

from typing import List, Optional, Tuple

from .spatialMap import SpatialMap


def check_self_collision(
    head: Tuple[int, int],
    body: List[Tuple[int, int]],
    spatial_map: SpatialMap,
) -> Optional[str]:
    """Check if head collides with any body segment.

    Args:
        head: (x, y) coordinates of the snake head.
        body: List of (x, y) tuples representing the snake's body (excluding head).
        spatial_map: SpatialMap instance containing the body segments.

    Returns:
        'self' if head is in the body, else None.

    Raises:
        ValueError: If head or body are malformed, or spatial_map is not a SpatialMap.
    """
    # Validate inputs
    if not isinstance(head, tuple) or len(head) != 2:
        raise ValueError("head must be a tuple of (x, y)")
    x, y = head
    if not isinstance(x, int) or not isinstance(y, int):
        raise ValueError("head coordinates must be integers")
    if not isinstance(body, list):
        raise ValueError("body must be a list of tuples")
    for seg in body:
        if not isinstance(seg, tuple) or len(seg) != 2:
            raise ValueError("each body segment must be a tuple of (x, y)")
        if not isinstance(seg[0], int) or not isinstance(seg[1], int):
            raise ValueError("body segment coordinates must be integers")
    if not isinstance(spatial_map, SpatialMap):
        raise ValueError("spatial_map must be a SpatialMap instance")

    # Check if head is present in the spatial map
    if spatial_map.contains(head):
        return "self"
    return None