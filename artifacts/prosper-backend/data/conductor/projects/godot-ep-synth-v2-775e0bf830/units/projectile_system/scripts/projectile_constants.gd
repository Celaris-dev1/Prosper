extends RefCounted

# Projectile constants for the Godot Ep Synth V2 game
# Centralized configuration for projectile behavior

# Projectile types
enum ProjectileType { PLAYER, ENEMY, BOSS }

# Movement
const SPEED_PLAYER: float = 800.0
const SPEED_ENEMY: float = 400.0
const SPEED_BOSS: float = 600.0

# Lifecycle
const LIFETIME_DEFAULT: float = 2.0
const LIFETIME_BOSS: float = 3.0

# Collision
const COLLISION_MASK_PLAYER: int = 0b0001
const COLLISION_MASK_ENEMY: int = 0b0010
const COLLISION_MASK_BOSS: int = 0b0100
const COLLISION_MASK_PICKUP: int = 0b1000

# Damage
const DAMAGE_PLAYER: int = 1
const DAMAGE_ENEMY: int = 1
const DAMAGE_BOSS: int = 2

# Visual
const SPRITE_SCALE_PLAYER: Vector2 = Vector2(0.8, 0.8)
const SPRITE_SCALE_ENEMY: Vector2 = Vector2(0.6, 0.6)
const SPRITE_SCALE_BOSS: Vector2 = Vector2(1.0, 1.0)

# Pooling
const POOL_INITIAL_SIZE: int = 50
const POOL_MAX_SIZE: int = 200

# Colors
const COLOR_PLAYER: Color = Color(0.2, 0.8, 1.0)
const COLOR_ENEMY: Color = Color(1.0, 0.3, 0.3)
const COLOR_BOSS: Color = Color(0.8, 0.2, 1.0)