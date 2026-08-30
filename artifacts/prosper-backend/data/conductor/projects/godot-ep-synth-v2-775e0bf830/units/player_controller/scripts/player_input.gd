extends Node
class_name PlayerInput

signal input_updated(direction: Vector2)
signal pause_requested

@export var enabled: bool = true
var _buffered_input: Vector2 = Vector2.ZERO

func _ready() -> void:
	_buffered_input = Vector2.ZERO

func _process(delta: float) -> void:
	if !enabled:
		return

	var direction: Vector2 = Vector2.ZERO
	if Input.is_action_pressed(PlayerConstants.INPUT_MOVE_UP):
		direction.y -= 1.0
	if Input.is_action_pressed(PlayerConstants.INPUT_MOVE_DOWN):
		direction.y += 1.0
	if Input.is_action_pressed(PlayerConstants.INPUT_MOVE_LEFT):
		direction.x -= 1.0
	if Input.is_action_pressed(PlayerConstants.INPUT_MOVE_RIGHT):
		direction.x += 1.0

	# Normalize to prevent diagonal speed exploit
	if direction.length() > 0:
		direction = direction.normalized()

	# Dead-zone handling for gamepad
	if direction.length() < PlayerConstants.DEAD_ZONE:
		direction = Vector2.ZERO

	_buffered_input = direction
	input_updated.emit(direction)

	if Input.is_action_just_pressed(PlayerConstants.INPUT_PAUSE):
		pause_requested.emit()

func get_buffered_input() -> Vector2:
	return _buffered_input

func set_enabled(value: bool) -> void:
	enabled = value