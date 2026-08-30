"""Constants for the Snake game."""

# Grid dimensions (number of cells)
GRID_WIDTH = 20
GRID_HEIGHT = 20

# Initial snake length
INITIAL_SNAKE_LENGTH = 3

# Starting position (middle of grid)
START_X = GRID_WIDTH // 2
START_Y = GRID_HEIGHT // 2

# Initial direction (right)
INITIAL_DIRECTION = "RIGHT"

# Movement deltas per direction
DIRECTION_DELTAS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0),
}

# Allowed key mappings (for input handler)
KEY_MAPPINGS = {
    "w": "UP",
    "s": "DOWN",
    "a": "LEFT",
    "d": "RIGHT",
    "arrow_up": "UP",
    "arrow_down": "DOWN",
    "arrow_left": "LEFT",
    "arrow_right": "RIGHT",
}