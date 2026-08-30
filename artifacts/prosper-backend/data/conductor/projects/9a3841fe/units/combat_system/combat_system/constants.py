"""Game constants for the combat system."""

# Dodge mechanics
DODGE_COOLDOWN: float = 0.5  # seconds between dodges
INVINCIBILITY_DURATION: float = 0.5  # seconds of invincibility after hit

# Hazard spawning
HAZARD_SPAWN_INTERVAL: float = 2.0  # base seconds between hazard spawns
HAZARD_TYPES: tuple[str, ...] = ("ice", "rock", "avalanche")  # supported hazard types

# Hitbox dimensions (placeholder values, adjustable per game balance)
HITBOX_WIDTH: float = 1.0
HITBOX_HEIGHT: float = 1.0