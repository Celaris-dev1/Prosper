extends RefCounted

## PlayerInput.gd - Handles WASD input with validation and edge cases
## Exported to be used by PlayerController

signal input_device_changed
signal input_buffered(direction: Vector2)

# Input actions
const INPUT_MOVE_UP := "move_up"
const INPUT_MOVE_DOWN := "move_down"
const INPUT_MOVE_LEFT := "move_left"
const INPUT_MOVE_RIGHT := "move_right"

# Input state
var input_vector: Vector2 = Vector2.ZERO
var last_input_vector: Vector2 = Vector2.ZERO
var input_buffer: Array[Vector2] = []
const MAX_INPUT_BUFFER := 4
var has_input_device: bool = true

## Initialize input system
func _init() -> void:
	_input_buffer.clear()
	reset_input()

## Reset input state
func reset_input() -> void:
	input_vector = Vector2.ZERO
	last_input_vector = Vector2.ZERO
	_input_buffer.clear()

## Process input from InputMap (call from _physics_process or _process)
func process_input() -> Vector2:
	last_input_vector = input_vector

	# Reset input vector
	input_vector = Vector2.ZERO

	# Check for input device presence
	if Input.get_connected_devices().size() == 0:
		has_input_device = false
		emit_signal("input_device_changed")
		return Vector2.ZERO

	has_input_device = true

	# Get input from action strengths
	var up := Input.get_action_strength(INPUT_MOVE_UP)
	var down := Input.get_action_strength(INPUT_MOVE_DOWN)
	var left := Input.get_action_strength(INPUT_MOVE_LEFT)
	var right := Input.get_action_strength(INPUT_MOVE_RIGHT)

	# Calculate raw input vector
	input_vector.y = down - up
	input_vector.x = right - left

	# Normalize to prevent diagonal speed exploit
	if input_vector.length_squared() > 1.0:
		input_vector = input_vector.normalized()

	# Buffer input if changed
	if input_vector != last_input_vector and input_vector.length_squared() > 0.01:
		_buffer_input(input_vector)

	return input_vector

## Buffer input for potential reconnection handling
func _buffer_input(direction: Vector2) -> void:
	input_buffer.append(direction)
	if input_buffer.size() > MAX_INPUT_BUFFER:
		input_buffer.pop_front()
	emit_signal("input_buffered", direction)

## Get the current input vector
func get_input_vector() -> Vector2:
	return input_vector

## Check if there's any input
func has_input() -> bool:
	return input_vector.length_squared() > 0.01

## Handle controller disconnect/reconnect
func check_input_device() -> bool:
	var connected := Input.get_connected_devices().size() > 0
	if connected != has_input_device:
		has_input_device = connected
		emit_signal("input_device_changed")
	return has_input_device

## Get buffered input (for reconnection recovery)
func get_buffered_input() -> Array[Vector2]:
	return input_buffer.duplicate()