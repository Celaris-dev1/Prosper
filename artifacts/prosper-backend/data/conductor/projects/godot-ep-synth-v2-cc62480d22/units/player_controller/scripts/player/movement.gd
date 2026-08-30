extends RefCounted

class_name Movement

const Constants = preload("res://scripts/player/constants.gd")

var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0
var screen_size: Vector2 = Vector2.ZERO

func _init(screen_size_vec: Vector2) -> void:
	screen_size = screen_size_vec

func update(delta: float, input_direction: Vector2, global_position: Vector2) -> void:
	if delta <= Constants.MIN_DELTA:
		return

	position = global_position
	rotation = _calculate_rotation(input_direction)
	velocity = _calculate_velocity(input_direction, delta)
	_position = _clamp_to_screen(global_position + velocity * delta)

func _calculate_rotation(input_direction: Vector2) -> float:
	if input_direction.length_squared() > 0.0:
		return input_direction.angle()
	return rotation

func _calculate_velocity(input_direction: Vector2, delta: float) -> Vector2:
	var target_velocity := input_direction * Constants.SPEED
	var acceleration := Constants.ACCELERATION * delta
	var friction := Constants.FRICTION * delta

	if input_direction.length_squared() > 0.0:
		velocity = velocity.move_toward(target_velocity, acceleration)
	else:
		velocity = velocity.move_toward(Vector2.ZERO, friction)
	return velocity

func _clamp_to_screen(new_position: Vector2) -> Vector2:
	var clamped_x := clamp(new_position.x, Constants.SCREEN_MARGIN, screen_size.x - Constants.SCREEN_MARGIN)
	var clamped_y := clamp(new_position.y, Constants.SCREEN_MARGIN, screen_size.y - Constants.SCREEN_MARGIN)
	return Vector2(clamped_x, clamped_y)

func get_velocity() -> Vector2:
	return velocity

func get_position() -> Vector2:
	return position

func get_rotation() -> float:
	return rotation