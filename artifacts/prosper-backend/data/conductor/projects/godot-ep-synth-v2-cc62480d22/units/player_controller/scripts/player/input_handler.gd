extends RefCounted

class_name InputHandler

const Constants = preload("res://scripts/player/constants.gd")

var _input_vector: Vector2 = Vector2.ZERO

func _init() -> void:
	pass

func get_input_direction() -> Vector2:
	var input_vector := Vector2.ZERO
	input_vector.x = Input.get_axis(Constants.ACTION_MOVE_RIGHT, Constants.ACTION_MOVE_LEFT)
	input_vector.y = Input.get_axis(Constants.ACTION_MOVE_DOWN, Constants.ACTION_MOVE_UP)
	_input_vector = input_vector
	return _input_vector

func is_any_input_pressed() -> bool:
	return _input_vector.length_squared() > 0.0