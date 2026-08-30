extends RefCounted
## Collision layer/mask constants for the game.
## Centralized to avoid magic numbers and ensure consistency.

# Player
const LAYER_PLAYER := 1
const MASK_PLAYER := 1 << 0

# Enemies
const LAYER_ENEMY := 2
const MASK_ENEMY := 1 << 1

# Projectiles (player and enemy)
const LAYER_PROJECTILE := 4
const MASK_PROJECTILE := 1 << 2

# Pickups
const LAYER_PICKUP := 8
const MASK_PICKUP := 1 << 3

# Boss
const LAYER_BOSS := 16
const MASK_BOSS := 1 << 4

# Static environment (walls, obstacles)
const LAYER_ENVIRONMENT := 32
const MASK_ENVIRONMENT := 1 << 5

# Helper to validate layer/mask setup
static func validate_collision_setup(node: Node2D) -> bool:
    if not node is Node2D:
        return false
    var collision_object = node.get_collision_object()
    if collision_object == null:
        return false
    return true