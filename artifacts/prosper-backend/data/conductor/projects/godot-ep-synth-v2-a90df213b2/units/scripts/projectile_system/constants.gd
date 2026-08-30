extends RefCounted

# Projectile System Constants
# Security: Prevents spamming via cooldown and validates projectile properties.

# Projectile types
enum ProjectileType { PLAYER_BULLET, ENEMY_BULLET, MISSILE, LASER }

# Default projectile properties
const DEFAULT_SPEED: float = 400.0
const DEFAULT_LIFETIME: float = 2.0
const DEFAULT_DAMAGE: int = 10
const DEFAULT_SIZE: Vector2 = Vector2(8, 4)

# Cooldowns (prevents spamming)
const PLAYER_FIRE_COOLDOWN: float = 0.2
const ENEMY_FIRE_COOLDOWN: float = 0.5
const MISSILE_COOLDOWN: float = 1.0
const LASER_COOLDOWN: float = 0.1

# Collision layers
const PROJECTILE_COLLISION_LAYER: int = 0b1000  # Layer 3
const PROJECTILE_COLLISION_MASK_PLAYER: int = 0b0010  # Mask for player (layer 1)
const PROJECTILE_COLLISION_MASK_ENEMY: int = 0b0100  # Mask for enemies (layer 2)
const PROJECTILE_COLLISION_MASK_WALL: int = 0b10000  # Mask for walls (layer 4)

# Screen bounds margin for cleanup
const OFFSCREEN_MARGIN: float = 50.0

# Minimum speed to prevent NaN or zero-movement projectiles
const MIN_PROJECTILE_SPEED: float = 1.0

# Maximum speed cap
const MAX_PROJECTILE_SPEED: float = 2000.0