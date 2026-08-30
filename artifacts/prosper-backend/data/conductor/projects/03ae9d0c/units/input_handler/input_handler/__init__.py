"""Input Handler package.

Public API:
- InputHandler: main class for processing keyboard and touch input.
- process_swipe: utility for converting swipe coordinates to a direction.
- DIRECTIONS: tuple of valid direction names.
- is_valid_direction: validation helper.
"""

from .handlers import InputHandler
from .swipe import process_swipe
from .keys import DIRECTIONS, is_valid_direction

__all__ = [
    'InputHandler',
    'process_swipe',
    'DIRECTIONS',
    'is_valid_direction',
]