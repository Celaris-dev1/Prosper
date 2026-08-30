extends RefCounted
class_name PlayerInputHandler

const Constants = preload("res://scripts/player_controller/player_constants.gd")

var input_vector: Vector2 = Vector2.ZERO
var is_shooting: bool = false

func _process(delta: float) -> void:
	input_vector = _get_movement_input()
	is_shooting = Input.is_action_just_pressed(Constants.ACTION_SHOOT)

func _get_movement_input() -> Vector2:
	var raw_input: Vector2 = Vector2(
		Input.get_axis(Constants.ACTION_MOVE_LEFT, Constants.ACTION_MOVE_RIGHT),
		Input.get_axis(Constants.ACTION_MOVE_UP, Constants.ACTION_MOVE_DOWN)
	)

	# Validate input vector (handle NaN/Infinity)
	if raw_input.x != raw_input.x or raw_input.y != raw_input.y or \
	   is_inf(raw_input.x) or is_inf(raw_input.y):
		return Vector2.ZERO

	return raw_input.clamped(1.0)