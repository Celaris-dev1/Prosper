"""
Constants for Balance Validator.
All thresholds and default values are defined here.
"""

# Default number of simulation iterations
DEFAULT_ITERATIONS = 1000

# TTK outlier threshold (in seconds)
DEFAULT_TTK_OUTLIER_THRESHOLD = 5.0

# Dominant strategy win rate threshold (above this is dominant)
DEFAULT_DOMINANT_WIN_RATE = 0.65

# Progression pacing: acceptable TTK increase per tier (relative)
DEFAULT_PACING_TOLERANCE = 0.2

# Simulation time step (seconds)
SIMULATION_TIME_STEP = 0.1

# Max simulation time (seconds)
MAX_SIMULATION_TIME = 60.0

# Value range validation
MIN_LOADOUT_LEVEL = 1
MAX_LOADOUT_LEVEL = 10
MIN_WEAPON_DAMAGE = 0.0
MAX_WEAPON_DAMAGE = 1000.0
MIN_WEAPON_FIRE_RATE = 0.0
MAX_WEAPON_FIRE_RATE = 100.0
MIN_WEAPON_ACCURACY = 0.0
MAX_WEAPON_ACCURACY = 1.0
MIN_PLAYER_HEALTH = 1.0
MAX_PLAYER_HEALTH = 1000.0
MIN_PLAYER_SHIELD = 0.0
MAX_PLAYER_SHIELD = 1000.0