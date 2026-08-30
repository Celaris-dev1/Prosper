extends RefCounted

## PlayerPhysics.gd - Handles movement physics and screen boundary clamping.

# Movement constants
const ACCELERATION := 800.0
const MAX_SPEED := 300.0
const FRICTION := 10.0
const ROTATION_SPEED := 5.0

# Screen boundaries (set by PlayerController)
var screen_boundary: Rect2 = Rect2(0, 0, 1000, 1000)
var sprite_size: Vector2 = Vector2(64, 64)

func _init() -> void:
	pass

## Update velocity based on input and physics
func update_velocity(current_velocity: Vector2, input_vector: Vector2, delta: float) -> Vector2:
	var new_velocity := current_velocity

	# Apply acceleration in input direction
	if input_vector.length() > 0:
		new_velocity += input_vector * ACCELERATION * delta
		# Clamp to max speed
		if new_velocity.length() > MAX_SPEED:
			new_velocity = new_velocity.normalized() * MAX_SPEED
	else:
		# Apply friction when no input
		var friction_amount := FRICTION * delta
		if new_velocity.length() > friction_amount:
			new_velocity -= new_velocity.normalized() * friction_amount
		else:
			new_velocity = Vector2.ZERO

	return new_velocity

## Clamp position to screen boundaries
func clamp_position(position: Vector2) -> Vector2:
	var clamped := position
	clamped.x = clamp(clamped.x, screen_boundary.position.x + sprite_size.x / 2, screen_boundary.end.x - sprite_size.x / 2)
	clamped.y = clamp(clamped.y, screen_boundary.position.y + sprite_size.y / 2, screen_boundary.end.y - sprite_size.y / 2)
	return clamped

## Set screen boundaries (called by PlayerController on ready)
func set_screen_boundary(boundary: Rect2) -> void:
	screen_boundary = boundary

## Set sprite size for boundary calculations
func set_sprite_size(size: Vector2) -> void:
	sprite_size = size