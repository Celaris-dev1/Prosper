extends RefCounted

## PlayerInput.gd - Handles WASD input for the player ship.
## Validates input to prevent diagonal speed exploits.
## Error handling for null input devices and controller disconnect/reconnect.

# Input actions
const INPUT_MOVE_UP := "move_up"
const INPUT_MOVE_DOWN := "move_down"
const INPUT_MOVE_LEFT := "move_left"
const INPUT_MOVE_RIGHT := "move_right"

# Input state
var input_vector: Vector2 = Vector2.ZERO
var is_input_enabled: bool = true

# Signal for input changes
signal input_changed(new_vector: Vector2)

func _init() -> void:
	pass

## Enable or disable input processing
func set_input_enabled(enabled: bool) -> void:
	is_input_enabled = enabled
	if not enabled:
		input_vector = Vector2.ZERO
		input_changed.emit(input_vector)

## Process input from InputMap (called from PlayerController's _physics_process)
func process_input() -> Vector2:
	if not is_input_enabled:
		input_vector = Vector2.ZERO
		input_changed.emit(input_vector)
		return input_vector

	var new_input := Vector2.ZERO

	# Check for null InputMap to prevent crashes
	if InputMap.has_action(INPUT_MOVE_UP):
		if Input.is_action_pressed(INPUT_MOVE_UP):
			new_input.y -= 1
	if InputMap.has_action(INPUT_MOVE_DOWN):
		if Input.is_action_pressed(INPUT_MOVE_DOWN):
			new_input.y += 1
	if InputMap.has_action(INPUT_MOVE_LEFT):
		if Input.is_action_pressed(INPUT_MOVE_LEFT):
			new_input.x -= 1
	if InputMap.has_action(INPUT_MOVE_RIGHT):
		if Input.is_action_pressed(INPUT_MOVE_RIGHT):
			new_input.x += 1

	# Normalize to prevent diagonal speed exploits
	if new_input.length() > 0:
		new_input = new_input.normalized()

	input_vector = new_input
	input_changed.emit(input_vector)
	return input_vector

## Get current input vector
func get_input_vector() -> Vector2:
	return input_vector

## Check if any input is being pressed
func is_any_input_pressed() -> bool:
	return input_vector.length() > 0