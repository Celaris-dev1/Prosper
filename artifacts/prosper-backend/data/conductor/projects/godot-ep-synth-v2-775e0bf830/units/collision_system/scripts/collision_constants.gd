extends RefCounted

## Collision layer and mask constants for the game.
## These must match the layer numbers configured in the Godot project settings.

# Player
const LAYER_PLAYER: int = 1
const MASK_PLAYER: int = 1 << 0

# Enemies
const LAYER_ENEMY: int = 2
const MASK_ENEMY: int = 1 << 1

# Projectiles (player and enemy)
const LAYER_PROJECTILE: int = 4
const MASK_PROJECTILE: int = 1 << 2

# Pickups
const LAYER_PICKUP: int = 8
const MASK_PICKUP: int = 1 << 3

# Collision masks for Area2D nodes
const MASK_PLAYER_PROJECTILE: int = MASK_ENEMY | MASK_PICKUP
const MASK_ENEMY_PROJECTILE: int = MASK_PLAYER | MASK_PICKUP
const MASK_PLAYER_BODY: int = MASK_ENEMY | MASK_PICKUP
const MASK_ENEMY_BODY: int = MASK_PLAYER | MASK_PROJECTILE

# Damage types
enum DamageType { PLAYER, ENEMY, ENVIRONMENT }

# Default immunity frame duration (seconds)
const DEFAULT_IMMUNITY_DURATION: float = 1.0