extends RefCounted
class_name PlayerInputHandler

const Constants = preload("res://systems/player_controller/constants.gd")

var input_vector: Vector2 = Vector2.ZERO
var rotation_input: float = 0.0

func _init() -> void:
	pass

func process_input(delta: float) -> void:
	input_vector = Vector2.ZERO
	rotation_input = 0.0

	var forward_pressed := Input.is_action_pressed(Constants.ACTION_MOVE_FORWARD)
	var backward_pressed := Input.is_action_pressed(Constants.ACTION_MOVE_BACKWARD)
	var left_pressed := Input.is_action_pressed(Constants.ACTION_ROTATE_LEFT)
	var right_pressed := Input.is_action_pressed(Constants.ACTION_ROTATE_RIGHT)

	# Handle movement input (WASD)
	if forward_pressed:
		input_vector.y -= 1.0
	if backward_pressed:
		input_vector.y += 1.0
	if Input.is_action_pressed("move_left"):
		input_vector.x -= 1.0
	if Input.is_action_pressed("move_right"):
		input_vector.x += 1.0

	# Normalize to prevent diagonal speed exploits
	if input_vector.length() > 0:
		input_vector = input_vector.normalized()

	# Handle rotation input
	if left_pressed:
		rotation_input -= 1.0
	if right_pressed:
		rotation_input += 1.0

	# Validate delta
	if delta <= 0.0 or delta > Constants.MAX_DELTA:
		delta = Constants.MAX_DELTA

	# Apply deadzone to prevent micro-movements
	if abs(input_vector.x) < Constants.INPUT_DEADZONE:
		input_vector.x = 0.0
	if abs(input_vector.y) < Constants.INPUT_DEADZONE:
		input_vector.y = 0.0
	if abs(rotation_input) < Constants.INPUT_DEADZONE:
		rotation_input = 0.0