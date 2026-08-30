extends RefCounted

## Handles movement physics for the player ship including:
## - Velocity-based movement with acceleration/deceleration
## - Screen boundary clamping
## - Rotation based on movement direction

## Current velocity
var velocity: Vector2 = Vector2.ZERO
## Current position (should be synced with the player node's position)
var position: Vector2 = Vector2.ZERO
## Current rotation in radians
var rotation: float = 0.0

## Movement parameters
@export var max_speed: float = 300.0
@export var acceleration: float = 1200.0
@export var deceleration: float = 800.0
@export var rotation_speed: float = 8.0

## Screen boundaries (set by player controller)
var screen_rect: Rect2 = Rect2(0, 0, 1024, 600)
## Ship's collision radius
@export var collision_radius: float = 16.0

## Update physics based on input vector and delta time
func update_physics(input_vector: Vector2, delta: float) -> void:
	# Apply acceleration based on input
	if input_vector.length() > 0:
		velocity = velocity.move_toward(input_vector * max_speed, acceleration * delta)
	else:
		# Apply deceleration when no input
		velocity = velocity.move_toward(Vector2.ZERO, deceleration * delta)

	# Update position
	position += velocity * delta

	# Clamp to screen boundaries
	_clamp_to_screen()

	# Update rotation to face movement direction
	if velocity.length() > 0.1:
		rotation = velocity.angle()

## Clamp position to screen boundaries with radius
func _clamp_to_screen() -> void:
	var clamped_position: Vector2 = position

	# Clamp with collision radius
	clamped_position.x = clamp(
		clamped_position.x,
		screen_rect.position.x + collision_radius,
		screen_rect.end.x - collision_radius
	)
	clamped_position.y = clamp(
		clamped_position.y,
		screen_rect.position.y + collision_radius,
		screen_rect.end.y - collision_radius
	)

	position = clamped_position

## Set the screen boundaries for clamping
func set_screen_boundaries(rect: Rect2) -> void:
	screen_rect = rect

## Reset physics state
func reset() -> void:
	velocity = Vector2.ZERO
	position = Vector2.ZERO
	rotation = 0.0