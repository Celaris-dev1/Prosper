extends RefCounted

## Handles raw input collection for the player ship.
## Validates input to prevent diagonal speed exploits and handles
## controller disconnect/reconnect gracefully.

## Emitted when the input vector changes (normalized direction)
signal input_vector_changed(vector: Vector2)
## Emitted when a controller is connected or disconnected
signal controller_status_changed(connected: bool, device_id: int)

## Current normalized input vector (WASD or left stick)
var current_input_vector: Vector2 = Vector2.ZERO
## Last frame's input vector for buffering
var _last_input_vector: Vector2 = Vector2.ZERO
## Track connected gamepads
var _connected_joysticks: Array = []
## Current active joystick ID (-1 for keyboard)
var _active_joystick_id: int = -1
## Input buffer for reconnect scenarios
var _input_buffer: Vector2 = Vector2.ZERO

## Sensitivity for gamepad deadzone
const JOYSTICK_DEADZONE: float = 0.15
## Time to buffer input during disconnect (seconds)
const INPUT_BUFFER_TIME: float = 0.2

func _init() -> void:
	_update_joystick_list()
	Input.add_joy_connection_changed_callback(_on_joy_connection_changed)

func _ready() -> void:
	pass

func _exit_tree() -> void:
	Input.remove_joy_connection_changed_callback(_on_joy_connection_changed)

## Update input state. Call this every frame from the player controller.
func update_input() -> Vector2:
	_last_input_vector = current_input_vector

	# Handle keyboard input
	var keyboard_vector: Vector2 = _get_keyboard_vector()

	# Handle gamepad input if available
	var gamepad_vector: Vector2 = _get_gamepad_vector()

	# Prioritize gamepad if connected, otherwise use keyboard
	if _active_joystick_id != -1 and _connected_joysticks.size() > 0:
		current_input_vector = gamepad_vector
	else:
		current_input_vector = keyboard_vector

	# Apply input buffer if we just reconnected
	if _input_buffer.length() > 0:
		current_input_vector = _input_buffer
		_input_buffer = Vector2.ZERO

	# Normalize to prevent diagonal speed exploits
	if current_input_vector.length() > 1.0:
		current_input_vector = current_input_vector.normalized()

	# Emit signal if vector changed
	if current_input_vector != _last_input_vector:
		input_vector_changed.emit(current_input_vector)

	return current_input_vector

## Get normalized input from keyboard (WASD)
func _get_keyboard_vector() -> Vector2:
	var vector: Vector2 = Vector2.ZERO
	if Input.is_action_pressed("move_right"):
		vector.x += 1.0
	if Input.is_action_pressed("move_left"):
		vector.x -= 1.0
	if Input.is_action_pressed("move_down"):
		vector.y += 1.0
	if Input.is_action_pressed("move_up"):
		vector.y -= 1.0
	return vector.normalized()

## Get normalized input from active gamepad
func _get_gamepad_vector() -> Vector2:
	if _active_joystick_id == -1 or _active_joystick_id >= _connected_joysticks.size():
		return Vector2.ZERO

	var joy_id: int = _active_joystick_id
	var left_stick: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down", joy_id)

	# Apply deadzone
	if left_stick.length() < JOYSTICK_DEADZONE:
		return Vector2.ZERO
	return left_stick.normalized()

## Update the list of connected joysticks
func _update_joystick_list() -> void:
	_connected_joysticks = Input.get_connected_joysticks()
	if _connected_joysticks.size() > 0 and _active_joystick_id == -1:
		_active_joystick_id = 0
		controller_status_changed.emit(true, _active_joystick_id)
	elif _connected_joysticks.size() == 0:
		_active_joystick_id = -1
		controller_status_changed.emit(false, -1)

## Callback for joystick connection changes
func _on_joy_connection_changed(device_id: int, connected: bool) -> void:
	_update_joystick_list()
	if connected and _active_joystick_id == -1:
		_active_joystick_id = device_id
		# Buffer current input for smooth transition
		_input_buffer = current_input_vector
	controller_status_changed.emit(connected, device_id)