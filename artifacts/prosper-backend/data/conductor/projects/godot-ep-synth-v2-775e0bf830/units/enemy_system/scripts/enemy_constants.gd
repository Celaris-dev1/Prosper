extends RefCounted

# Enemy constants for tuning and configuration
const ENEMY_BASE_SPEED: float = 150.0
const ENEMY_BASE_HEALTH: int = 100
const ENEMY_BASE_DAMAGE: int = 10
const ENEMY_BASE_SCORE: int = 50

const ENEMY_SPRITE_SIZE: Vector2 = Vector2(32, 32)
const ENEMY_COLLISION_SHAPE_RADIUS: float = 12.0

const ENEMY_SPAWN_MARGIN: float = 50.0  # Minimum distance from screen edge
const ENEMY_DESPAWN_MARGIN: float = 100.0  # Distance from screen edge to despawn

const ENEMY_DETECTION_RADIUS: float = 300.0  # Range to detect player
const ENEMY_ATTACK_COOLDOWN: float = 1.0  # Seconds between attacks

# Enemy types (extendable)
enum EnemyType { BASIC, FAST, TANK, RANGED }

# Movement modes
enum MovementMode { DIRECT, PATHFINDING, WANDER }

# Export constants for use in editor
const ENEMY_TYPES: Dictionary = {
	"BASIC": EnemyType.BASIC,
	"FAST": EnemyType.FAST,
	"TANK": EnemyType.TANK,
	"RANGED": EnemyType.RANGED
}

const MOVEMENT_MODES: Dictionary = {
	"DIRECT": MovementMode.DIRECT,
	"PATHFINDING": MovementMode.PATHFINDING,
	"WANDER": MovementMode.WANDER
}