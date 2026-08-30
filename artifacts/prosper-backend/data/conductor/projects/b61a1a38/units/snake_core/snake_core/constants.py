"""Constants for the Snake Eater game core logic."""

GRID_SIZE = 20
INITIAL_LENGTH = 3
MOVE_SPEED_MS = 200

# Direction vectors: (dx, dy)
DIRECTIONS = {
    'UP': (0, -1),
    'DOWN': (0, 1),
    'LEFT': (-1, 0),
    'RIGHT': (1, 0),
}