extends RefCounted

# Collision cooldown in seconds to prevent rapid multi-hits
const COLLISION_COOLDOWN: float = 0.1
# Default damage multiplier for critical hits
const CRITICAL_MULTIPLIER: float = 1.5
# Maximum distance for proximity-based collision checks
const MAX_COLLISION_DISTANCE: float = 200.0
# Layer names for validation
const LAYER_PLAYER: String = "player"
const LAYER_ENEMY: String = "enemy"
const LAYER_PROJECTILE: String = "projectile"
const LAYER_PICKUP: String = "pickup"