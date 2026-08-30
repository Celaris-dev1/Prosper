extends RefCounted

## PlayerInput: Handles WASD input for the player ship.
## Validates input to prevent diagonal speed exploits and handles edge cases like controller disconnect/reconnect.

signal input_device_changed

# Input vector (normalized)
var input_vector: Vector2 = Vector2.ZERO
# Whether input is currently enabled
var input_enabled: bool = true
# Last known input device (for reconnection handling)
var last_input_device: int = -1

## Update input state based on current input actions
func update_input() -> void:
	if not input_enabled:
		input_vector = Vector2.ZERO
		return

	var new_input: Vector2 = Vector2.ZERO

	# Check for WASD or arrow keys
	if Input.is_action_pressed("ui_right") or Input.is_action_pressed("move_right"):
		new_input.x += 1.0
	if Input.is_action_pressed("ui_left") or Input.is_action_pressed("move_left"):
		new_input.x -= 1.0
	if Input.is_action_pressed("ui_down") or Input.is_action_pressed("move_down"):
		new_input.y += 1.0
	if Input.is_action_pressed("ui_up") or Input.is_action_pressed("move_up"):
		new_input.y -= 1.0

	# Normalize to prevent diagonal speed exploits
	if new_input.length() > 0:
		new_input = new_input.normalized()

	# Check for controller disconnect/reconnect
	var current_device: int = _get_current_input_device()
	if current_device != last_input_device:
		last_input_device = current_device
		input_device_changed.emit()

	input_vector = new_input

## Get the current input device ID (returns -1 if no device)
func _get_current_input_device() -> int:
	for i in range(Input.get_connected_devices().size()):
		var device: int = Input.get_connected_devices()[i]
		if Input.is_joy_known(device):
			return device
	return -1

## Enable or disable input processing
func set_input_enabled(enabled: bool) -> void:
	input_enabled = enabled
	if not enabled:
		input_vector = Vector2.ZERO

## Get the current input vector
func get_input_vector() -> Vector2:
	return input_vector