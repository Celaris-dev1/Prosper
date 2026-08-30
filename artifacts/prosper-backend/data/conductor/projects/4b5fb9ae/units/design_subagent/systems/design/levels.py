"""
Level definitions for Flappy Orbit.
Procedural generation parameters based on difficulty tiers.
"""

LEVELS = [
    {
        "id": 1,
        "name": "Low Orbit",
        "difficulty": 1,
        "asteroid_speed_multiplier": 1.0,
        "gap_multiplier": 1.0,
        "spawn_interval_multiplier": 1.0,
        "description": "Gentle introduction to asteroid fields.",
    },
    {
        "id": 2,
        "name": "Asteroid Belt",
        "difficulty": 2,
        "asteroid_speed_multiplier": 1.2,
        "gap_multiplier": 0.9,
        "spawn_interval_multiplier": 0.9,
        "description": "Tighter gaps and faster rocks.",
    },
    {
        "id": 3,
        "name": "Debris Storm",
        "difficulty": 3,
        "asteroid_speed_multiplier": 1.5,
        "gap_multiplier": 0.8,
        "spawn_interval_multiplier": 0.8,
        "description": "Rapid fire asteroids with narrow passages.",
    },
    {
        "id": 4,
        "name": "Kessler Cascade",
        "difficulty": 4,
        "asteroid_speed_multiplier": 1.8,
        "gap_multiplier": 0.7,
        "spawn_interval_multiplier": 0.7,
        "description": "Extreme challenge for veteran pilots.",
    },
]

def get_level(level_id):
    """Return a level definition by ID, or None if not found."""
    for level in LEVELS:
        if level["id"] == level_id:
            return level
    return None

def validate_levels(levels=None):
    """Ensure all levels have required fields and sane multipliers."""
    levels = levels or LEVELS
    errors = []
    for level in levels:
        if "id" not in level or not isinstance(level["id"], int):
            errors.append("Level missing integer id")
        if "difficulty" not in level or level["difficulty"] < 1:
            errors.append(f"Level {level.get('id')} invalid difficulty")
        for key in ("asteroid_speed_multiplier", "gap_multiplier", "spawn_interval_multiplier"):
            if key not in level or level[key] <= 0:
                errors.append(f"Level {level.get('id')} invalid {key}")
    return errors