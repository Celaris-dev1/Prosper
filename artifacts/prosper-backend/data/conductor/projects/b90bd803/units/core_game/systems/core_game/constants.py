"""
Constants for the Snake Micro game.
"""
# Grid dimensions
GRID_WIDTH = 20
GRID_HEIGHT = 20

# Initial snake length
INITIAL_SNAKE_LENGTH = 3

# Direction vectors (dx, dy)
DIRECTIONS = {
    'UP': (0, -1),
    'DOWN': (0, 1),
    'LEFT': (-1, 0),
    'RIGHT': (1, 0)
}

# Opposite direction mapping (to prevent reversing)
OPPOSITE_DIRECTIONS = {
    'UP': 'DOWN',
    'DOWN': 'UP',
    'LEFT': 'RIGHT',
    'RIGHT': 'LEFT'
}