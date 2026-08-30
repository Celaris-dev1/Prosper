extends RefCounted

class_name PlayerMovement

const Constants = preload("res://scripts/scoring_system/constants.gd")

var velocity: Vector2 = Vector2.ZERO
var current_rotation: float = 0.0

func _init() -> void:
	pass

func update_movement(input_dir: Vector2, rotation_delta: float, delta: float, viewport_rect: Rect2) -> Vector2:
	if delta <= Constants.MIN_DELTA:
		return velocity

	# Apply rotation
	current_rotation += rotation_delta * Constants.ROTATION_SPEED

	# Calculate target velocity from input
	var target_velocity: Vector2 = input_dir * Constants.SPEED

	# Apply acceleration towards target velocity
	if input_dir.length() > 0.0:
		velocity = velocity.move_toward(target_velocity, Constants.ACCELERATION * delta)
	else:
		# Apply friction when no input
		velocity = velocity.move_toward(Vector2.ZERO, Constants.FRICTION * delta)

	# Clamp to screen bounds
	var margin: float = Constants.SCREEN_MARGIN
	var new_position: Vector2 = _clamp_to_screen(velocity * delta, viewport_rect, margin)

	return new_position

func _clamp_to_screen(position: Vector2, viewport_rect: Rect2, margin: float) -> Vector2:
	var clamped_x: float = clamp(position.x, viewport_rect.position.x + margin, viewport_rect.end.x - margin)
	var clamped_y: float = clamp(position.y, viewport_rect.position.y + margin, viewport_rect.end.y - margin)
	return Vector2(clamped_x, clamped_y)