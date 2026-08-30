"""Validation utilities for snake direction input."""
from .constants import Direction, KEY_MAP, VALID_KEYS

def is_valid_key(key):
    """Return True if the key is a recognized movement key."""
    return key in VALID_KEYS

def get_direction(key):
    """Return the Direction associated with a key, or None if invalid."""
    return KEY_MAP.get(key)

def is_reverse(current_dir, new_dir):
    """Return True if new_dir is the opposite of current_dir."""
    return (current_dir == Direction.UP and new_dir == Direction.DOWN) or \
           (current_dir == Direction.DOWN and new_dir == Direction.UP) or \
           (current_dir == Direction.LEFT and new_dir == Direction.RIGHT) or \
           (current_dir == Direction.RIGHT and new_dir == Direction.LEFT)

def validate_key(current_dir, key):
    """
    Validate a key press against the current direction.
    Returns the new Direction if the key is valid and not a reverse move,
    otherwise returns None.
    """
    if not is_valid_key(key):
        return None
    new_dir = get_direction(key)
    if new_dir is None:
        return None
    if is_reverse(current_dir, new_dir):
        return None
    return new_dir