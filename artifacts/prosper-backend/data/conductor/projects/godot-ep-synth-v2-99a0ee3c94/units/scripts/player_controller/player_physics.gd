extends RefCounted

## PlayerPhysics.gd - Handles movement physics and screen boundary clamping
## Exported to be used by PlayerController

# Physics constants
const BASE_SPEED := 200.0
const ACCELERATION := 1500.0
const FRICTION := 1000.0
const ROTATION_SPEED := 8.0

# Screen boundaries (set by PlayerController)
var screen_boundary: Rect2 = Rect2(0, 0, 1000, 1000)
var is_boundary_enabled: bool = true

# Physics state
var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0
var sprite: Sprite2D

## Initialize physics system
func _init(sprite_node: Sprite2D) -> void:
	sprite = sprite_node
	position = sprite.position
	rotation = sprite.rotation

## Update physics (call from _physics_process)
func update_physics(input_direction: Vector2, speed_multiplier: float, delta: float) -> void:
	if sprite == null:
		return

	# Calculate target velocity from input
	var target_velocity := input_direction * BASE_SPEED * speed_multiplier

	# Apply acceleration
	if input_direction.length_squared() > 0.01:
		velocity = velocity.move_toward(target_velocity, ACCELERATION * delta)
	else:
		# Apply friction when no input
		velocity = velocity.move_toward(Vector2.ZERO, FRICTION * delta)

	# Update position
	position += velocity * delta

	# Update rotation to face movement direction
	if velocity.length() > 0.1:
		rotation = velocity.angle()

	# Clamp to screen boundaries
	if is_boundary_enabled:
		_clamp_to_boundaries()

	# Apply to sprite
	sprite.position = position
	sprite.rotation = rotation

## Set screen boundaries
func set_screen_boundary(boundary: Rect2) -> void:
	screen_boundary = boundary
	is_boundary_enabled = true

## Disable boundary clamping
func disable_boundary_clamping() -> void:
	is_boundary_enabled = false

## Enable boundary clamping
func enable_boundary_clamping() -> void:
	is_boundary_enabled = true

## Clamp position to screen boundaries
func _clamp_to_boundaries() -> void:
	var sprite_size := sprite.get_rect().size
	var half_size := sprite_size * 0.5

	position.x = clamp(position.x, screen_boundary.position.x + half_size.x, screen_boundary.end.x - half_size.x)
	position.y = clamp(position.y, screen_boundary.position.y + half_size.y, screen_boundary.end.y - half_size.y)

## Get current velocity
func get_velocity() -> Vector2:
	return velocity

## Get current position
func get_position() -> Vector2:
	return position

## Get current rotation
func get_rotation() -> float:
	return rotation

## Reset physics state
func reset_physics() -> void:
	velocity = Vector2.ZERO
	if sprite != null:
		position = screen_boundary.get_center()
		sprite.position = position
		sprite.rotation = 0.0
		rotation = 0.0