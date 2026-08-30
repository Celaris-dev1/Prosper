extends RefCounted

## Handles raw input collection and validation for the player ship.
## Supports keyboard (WASD) and gamepad with disconnect/reconnect resilience.
## Validates input to prevent diagonal speed exploits.

signal input_device_changed

@export var move_speed: float = 300.0
@export var diagonal_compensation: float = 0.7071  # 1/sqrt(2)

var _input_vector: Vector2 = Vector2.ZERO
var _last_active_device_id: int = -1
var _buffered_input: Vector2 = Vector2.ZERO
var _is_buffering: bool = false

func _init() -> void:
	_input_vector = Vector2.ZERO
	_last_active_device_id = -1
	_buffered_input = Vector2.ZERO
	_is_buffering = false

## Returns the current normalized input vector (accounting for diagonal compensation)
func get_input_vector() -> Vector2:
	return _input_vector

## Returns true if any movement input is currently active
func is_moving() -> bool:
	return _input_vector.length_squared() > 0.01

## Processes input for the current frame. Call this from _physics_process.
func process_input() -> void:
	var new_vector: Vector2 = Vector2.ZERO

	# Keyboard input (WASD)
	if Input.is_action_pressed("move_up"):
		new_vector.y -= 1.0
	if Input.is_action_pressed("move_down"):
		new_vector.y += 1.0
	if Input.is_action_pressed("move_left"):
		new_vector.x -= 1.0
	if Input.is_action_pressed("move_right"):
		new_vector.x += 1.0

	# Gamepad input (left stick)
	var gamepad_count: int = Input.get_connected_joypads().size()
	for joypad_id in Input.get_connected_joypads():
		var joy_x: float = Input.get_joy_axis(joypad_id, JOY_AXIS_LEFT_X)
		var joy_y: float = Input.get_joy_axis(joypad_id, JOY_AXIS_LEFT_Y)

		# Apply deadzone
		if abs(joy_x) > 0.1 or abs(joy_y) > 0.1:
			new_vector.x += joy_x
			new_vector.y += joy_y
			_last_active_device_id = joypad_id

	# Normalize diagonal movement to prevent speed exploits
	if new_vector.length_squared() > 0:
		new_vector = new_vector.normalized()
		# Apply diagonal compensation for smoother movement
		if abs(new_vector.x) > 0.1 and abs(new_vector.y) > 0.1:
			new_vector *= diagonal_compensation

	# Check for device disconnect
	if _last_active_device_id != -1 and not Input.get_connected_joypads().has(_last_active_device_id):
		_last_active_device_id = -1
		input_device_changed.emit()

	_input_vector = new_vector

## Starts buffering input (for controller reconnect scenarios)
func start_input_buffering() -> void:
	_is_buffering = true
	_buffered_input = _input_vector

## Stops buffering and applies any buffered input
func stop_input_buffering() -> void:
	_is_buffering = false
	if _buffered_input.length_squared() > 0:
		_input_vector = _buffered_input
		_buffered_input = Vector2.ZERO

## Returns the last active device ID (-1 for keyboard)
func get_last_active_device_id() -> int:
	return _last_active_device_id