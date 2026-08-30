"""Default game configuration constants."""

DEFAULT_CONFIG = {
    "grid_size": 20,          # 20x20 grid
    "initial_speed_ms": 150,  # ms per step
    "speed_increment_ms": 5,  # ms faster per food
    "max_speed_ms": 50,       # fastest allowed (floor)
    "food_spawn_count": 1,    # number of food pellets at once
    "wall_collision": True,   # walls kill the snake
    "level_duration_s": 30,   # seconds per level
}

# Allowed ranges for validation
VALID_RANGES = {
    "grid_size": (1, 1000),          # at least 1, reasonable upper bound
    "initial_speed_ms": (10, 2000),  # per spec
    "speed_increment_ms": (1, 100),
    "max_speed_ms": (10, 2000),
    "food_spawn_count": (1, 100),
    "level_duration_s": (1, 3600),
}