"""Configuration constants for economy engine."""

# Base price for each resource (credits per unit)
BASE_PRICES = {
    'iron': 10.0,
    'copper': 15.0,
    'titanium': 50.0,
    'gold': 100.0,
    'food': 5.0,
    'water': 2.0,
    'fuel': 20.0,
    'electronics': 80.0,
    'silicon': 25.0,
    'rare_earth': 200.0,
}

# Price volatility factor (0.0 to 1.0) – higher means more fluctuation
VOLATILITY = 0.3

# Time step for price simulation (in game minutes)
PRICE_UPDATE_INTERVAL = 5

# Maximum trade order size per player per item
MAX_ORDER_SIZE = 1000

# Harvesting cooldown (seconds)
HARVEST_COOLDOWN = 10

# Default player credits at start
DEFAULT_CREDITS = 1000