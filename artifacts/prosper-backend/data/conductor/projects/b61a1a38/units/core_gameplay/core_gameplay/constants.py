"""
Constants for the Snake Eater Reborn game.
"""

# Game Grid Dimensions
GRID_WIDTH = 20
GRID_HEIGHT = 20

# Snake Properties
INITIAL_SNAKE_LENGTH = 3
INITIAL_SNAKE_DIRECTION = "RIGHT" # "UP", "DOWN", "LEFT", "RIGHT"
SNAKE_COLOR = "#00FF00" # Green

# Food Properties
FOOD_COLOR = "#FF0000" # Red

# Game Speed (updates per second)
GAME_SPEED_FPS = 10

# Scoring
SCORE_PER_FOOD = 10

# Directions mapping
DIRECTIONS = {
    "UP": (0, -1),
    "DOWN": (0, 1),
    "LEFT": (-1, 0),
    "RIGHT": (1, 0)
}

# Opposite directions to prevent immediate U-turns
OPPOSITE_DIRECTIONS = {
    "UP": "DOWN",
    "DOWN": "UP",
    "LEFT": "RIGHT",
    "RIGHT": "LEFT"
}