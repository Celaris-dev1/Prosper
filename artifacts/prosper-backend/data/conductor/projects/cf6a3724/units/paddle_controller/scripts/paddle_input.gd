extends RefCounted

class_name PaddleInput

signal move_left
signal move_right
signal stop_moving

const PaddleConfig := preload("res://scripts/paddle_config.gd")

var config: PaddleConfig

func _init() -> void:
	config = PaddleConfig.new()

func process_input(_delta: float) -> void:
	var left_pressed: bool = Input.is_action_pressed(config.ACTION_MOVE_LEFT)
	var right_pressed: bool = Input.is_action_pressed(config.ACTION_MOVE_RIGHT)

	if left_pressed and not right_pressed:
		move_left.emit()
	elif right_pressed and not left_pressed:
		move_right.emit()
	else:
		stop_moving.emit()

func get_input_vector() -> Vector2:
	var left: float = 1.0 if Input.is_action_pressed(config.ACTION_MOVE_LEFT) else 0.0
	var right: float = 1.0 if Input.is_action_pressed(config.ACTION_MOVE_RIGHT) else 0.0
	return Vector2(right - left, 0.0)