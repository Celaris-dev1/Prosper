extends RefCounted

## PlayerPhysics: Handles movement physics and screen boundary clamping for the player ship.

# Current velocity of the player
var velocity: Vector2 = Vector2.ZERO
# Maximum speed of the player
var max_speed: float = 300.0
# Acceleration rate
var acceleration: float = 1200.0
# Friction coefficient
var friction: float = 800.0
# Screen boundaries (set externally)
var screen_boundaries: Rect2 = Rect2(0, 0, 1024, 600)
# Player's collision shape radius (for boundary clamping)
var collision_radius: float = 16.0

## Initialize with optional parameters
func _init(
	max_speed_val: float = 300.0,
	acceleration_val: float = 1200.0,
	friction_val: float = 800.0
) -> void:
	max_speed = max_speed_val
	acceleration = acceleration_val
	friction = friction_val

## Update physics based on input vector and delta time
func update_physics(input_vector: Vector2, delta: float) -> void:
	# Apply acceleration based on input
	if input_vector.length() > 0:
		velocity += input_vector * acceleration * delta
		# Clamp to max speed
		if velocity.length() > max_speed:
			velocity = velocity.normalized() * max_speed
	else:
		# Apply friction when no input
		var friction_force: float = friction * delta
		if velocity.length() > friction_force:
			velocity -= velocity.normalized() * friction_force
		else:
			velocity = Vector2.ZERO

## Clamp the player's position to screen boundaries
func clamp_position(position: Vector2) -> Vector2:
	var clamped_position: Vector2 = position
	clamped_position.x = clamp(
		clamped_position.x,
		screen_boundaries.position.x + collision_radius,
		screen_boundaries.end.x - collision_radius
	)
	clamped_position.y = clamp(
		clamped_position.y,
		screen_boundaries.position.y + collision_radius,
		screen_boundaries.end.y - collision_radius
	)
	return clamped_position

## Set the screen boundaries for clamping
func set_screen_boundaries(boundaries: Rect2) -> void:
	screen_boundaries = boundaries

## Set the player's collision radius
func set_collision_radius(radius: float) -> void:
	collision_radius = radius

## Get the current velocity
func get_velocity() -> Vector2:
	return velocity

## Set the velocity directly (useful for external forces)
func set_velocity(new_velocity: Vector2) -> void:
	velocity = new_velocity