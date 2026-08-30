"""Constants for the input system."""

from typing import Dict, Tuple

# Direction vectors for arrow keys
KEY_CODES: Dict[str, Tuple[int, int]] = {
    "ArrowUp": (0, -1),
    "ArrowDown": (0, 1),
    "ArrowLeft": (-1, 0),
    "ArrowRight": (1, 0),
}

# Set of valid key codes for quick validation
VALID_KEYS = frozenset(KEY_CODES.keys())

# Mapping of a direction to its opposite
OPPOSITE: Dict[Tuple[int, int], Tuple[int, int]] = {
    (0, -1): (0, 1),
    (0, 1): (0, -1),
    (-1, 0): (1, 0),
    (1, 0): (-1, 0),
}

# Maximum number of queued direction changes
MAX_QUEUE_SIZE = 3