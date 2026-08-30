extends RefCounted
class_name InputHandler

const Constants = preload("res://systems/player_controller/constants.gd")

@export var enabled: bool = true

var _input_map: Dictionary = {}

func _init() -> void:
	_input_map = {
		Constants.INPUT_MOVE_FORWARD: false,
		Constants.INPUT_MOVE_BACKWARD: false,
		Constants.INPUT_ROTATE_LEFT: false,
		Constants.INPUT_ROTATE_RIGHT: false
	}

func process_input(delta: float) -> Dictionary:
	if not enabled:
		return _get_zero_input()

	_input_map[Constants.INPUT_MOVE_FORWARD] = Input.is_action_pressed(Constants.INPUT_MOVE_FORWARD)
	_input_map[Constants.INPUT_MOVE_BACKWARD] = Input.is_action_pressed(Constants.INPUT_MOVE_BACKWARD)
	_input_map[Constants.INPUT_ROTATE_LEFT] = Input.is_action_pressed(Constants.INPUT_ROTATE_LEFT)
	_input_map[Constants.INPUT_ROTATE_RIGHT] = Input.is_action_pressed(Constants.INPUT_ROTATE_RIGHT)

	return _validate_input(_input_map)

func _get_zero_input() -> Dictionary:
	return {
		Constants.INPUT_MOVE_FORWARD: false,
		Constants.INPUT_MOVE_BACKWARD: false,
		Constants.INPUT_ROTATE_LEFT: false,
		Constants.INPUT_ROTATE_RIGHT: false
	}

func _validate_input(input_map: Dictionary) -> Dictionary:
	# Prevent diagonal speed exploit by normalizing movement
	var move_forward := input_map[Constants.INPUT_MOVE_FORWARD]
	var move_backward := input_map[Constants.INPUT_MOVE_BACKWARD]

	# If both forward and backward are pressed, cancel movement
	if move_forward and move_backward:
		input_map[Constants.INPUT_MOVE_FORWARD] = false
		input_map[Constants.INPUT_MOVE_BACKWARD] = false

	return input_map