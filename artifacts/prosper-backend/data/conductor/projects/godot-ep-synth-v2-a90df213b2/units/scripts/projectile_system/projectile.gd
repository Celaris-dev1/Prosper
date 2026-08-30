extends Area2D

class_name Projectile

# Emitted when the projectile hits something
const ProjectileCollision = preload("res://scripts/projectile_system/collision.gd")
signal hit(body: Node2D)
# Emitted when the projectile goes off-screen or expires
signal expired

# Exported properties (editable in scene)
@export var speed: float = 400.0
@export var direction: Vector2 = Vector2.RIGHT
@export var lifetime: float = 2.0
@export var damage: int = 10
@export var projectile_type: ProjectileType = ProjectileType.PLAYER_BULLET

# Internal
var _time_alive: float = 0.0
var _velocity: Vector2 = Vector2.ZERO
var _spawner: Node2D

func _ready() -> void:
	# Validate direction and speed to prevent NaN
	direction = _validate_direction(direction)
	speed = _validate_speed(speed)
	_velocity = direction * speed

	# Set collision layers/masks based on type
	_match_collision_layers()

	# Start lifetime timer
	$LifetimeTimer.start(lifetime)

func _process(delta: float) -> void:
	# Move projectile
	position += _velocity * delta
	_time_alive += delta

	# Check for off-screen cleanup
	if _is_off_screen():
		queue_free()
		expired.emit()

func _on_body_entered(body: Node2D) -> void:
	if ProjectileCollision.new().is_valid_hit(body):
		hit.emit(body)
		queue_free()

func _on_lifetime_timeout() -> void:
	queue_free()
	expired.emit()

# --- Helpers ---
func _validate_direction(dir: Vector2) -> Vector2:
	if dir.length() < 0.001:  # Near-zero vector
		return Vector2.RIGHT
	return dir.normalized()

func _validate_speed(s: float) -> float:
	s = max(s, Constants.MIN_PROJECTILE_SPEED)
	s = min(s, Constants.MAX_PROJECTILE_SPEED)
	return s

func _is_off_screen() -> bool:
	var viewport_rect: Rect2 = get_viewport_rect()
	var margin: float = Constants.OFFSCREEN_MARGIN
	return (
		position.x < viewport_rect.position.x - margin or
		position.x > viewport_rect.end.x + margin or
		position.y < viewport_rect.position.y - margin or
		position.y > viewport_rect.end.y + margin
	)

func _match_collision_layers() -> void:
	match projectile_type:
		ProjectileType.PLAYER_BULLET:
			collision_layer = Constants.PROJECTILE_COLLISION_LAYER
			collision_mask = Constants.PROJECTILE_COLLISION_MASK_ENEMY | Constants.PROJECTILE_COLLISION_MASK_WALL
		ProjectileType.ENEMY_BULLET:
			collision_layer = Constants.PROJECTILE_COLLISION_LAYER
			collision_mask = Constants.PROJECTILE_COLLISION_MASK_PLAYER | Constants.PROJECTILE_COLLISION_MASK_WALL
		ProjectileType.MISSILE:
			collision_layer = Constants.PROJECTILE_COLLISION_LAYER
			collision_mask = Constants.PROJECTILE_COLLISION_MASK_PLAYER | Constants.PROJECTILE_COLLISION_MASK_ENEMY | Constants.PROJECTILE_COLLISION_MASK_WALL
		ProjectileType.LASER:
			collision_layer = Constants.PROJECTILE_COLLISION_LAYER
			collision_mask = Constants.PROJECTILE_COLLISION_MASK_PLAYER | Constants.PROJECTILE_COLLISION_MASK_ENEMY | Constants.PROJECTILE_COLLISION_MASK_WALL

func set_spawner(spawner: Node2D) -> void:
	_spawner = spawner