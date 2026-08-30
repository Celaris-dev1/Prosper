extends RefCounted

## Handles movement physics and screen boundary clamping for the player ship.

@export var max_velocity: float = 400.0
@export var acceleration: float = 20.0
@export var friction: float = 15.0
@export var rotation_speed: float = 5.0
@export var screen_margin: float = 20.0

var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0
var screen_size: Vector2 = Vector2.ZERO

func _init() -> void:
	velocity = Vector2.ZERO
	position = Vector2.ZERO
	rotation = 0.0
	screen_size = Vector2.ZERO

## Initializes with the current viewport size
func initialize(viewport_size: Vector2) -> void:
	screen_size = viewport_size

## Updates physics based on input vector and delta time
func update_physics(input_vector: Vector2, delta: float, move_speed: float) -> void:
	# Apply acceleration based on input
	if input_vector.length_squared() > 0.01:
		var target_velocity: Vector2 = input_vector * move_speed
		velocity = velocity.move_toward(target_velocity, acceleration * delta)
	else:
		# Apply friction when no input
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)

	# Clamp velocity to maximum
	if velocity.length() > max_velocity:
		velocity = velocity.normalized() * max_velocity

	# Update position
	position += velocity * delta

	# Update rotation to face movement direction (if moving)
	if velocity.length() > 0.1:
		rotation = velocity.angle()

	# Clamp to screen boundaries
	clamp_to_screen()

## Clamps the player position to stay within screen bounds
func clamp_to_screen() -> void:
	var half_size: Vector2 = Vector2(screen_margin, screen_margin)
	var min_pos: Vector2 = half_size
	var max_pos: Vector2 = screen_size - half_size

	position.x = clamp(position.x, min_pos.x, max_pos.x)
	position.y = clamp(position.y, min_pos.y, max_pos.y)

## Sets the screen size (call when viewport changes)
func set_screen_size(new_size: Vector2) -> void:
	screen_size = new_size
	clamp_to_screen()

## Resets physics state
func reset() -> void:
	velocity = Vector2.ZERO
	position = screen_size / 2.0
	rotation = 0.0

## Returns the current velocity
func get_velocity() -> Vector2:
	return velocity

## Returns the current position
func get_position() -> Vector2:
	return position

## Returns the current rotation
func get_rotation() -> float:
	return rotation