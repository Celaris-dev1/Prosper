extends RefCounted

# Projectile constants for the Godot Ep Synth V2 game
# Centralized configuration for projectile behavior

# Default projectile properties
const DEFAULT_SPEED: float = 400.0
const DEFAULT_LIFETIME: float = 5.0  # Seconds before auto-despawn
const DEFAULT_DAMAGE: int = 1
const DEFAULT_SIZE: Vector2 = Vector2(8, 8)

# Projectile types
enum ProjectileType { PLAYER, ENEMY, BOSS }

# Collision layers/masks (adjust based on your project's physics layers)
const PROJECTILE_COLLISION_LAYER: int = 1 << 3
const PROJECTILE_COLLISION_MASK_PLAYER: int = 1 << 0  # Player layer
const PROJECTILE_COLLISION_MASK_ENEMY: int = 1 << 1  # Enemy layer
const PROJECTILE_COLLISION_MASK_WORLD: int = 1 << 2  # World/obstacles

# Pool settings
const POOL_INITIAL_SIZE: int = 50
const POOL_MAX_SIZE: int = 200

# Visual properties
const DEFAULT_COLOR_PLAYER: Color = Color(0, 1, 1)  # Cyan
const DEFAULT_COLOR_ENEMY: Color = Color(1, 0.5, 0)  # Orange
const DEFAULT_COLOR_BOSS: Color = Color(1, 0, 1)  # Magenta