extends RefCounted
class_name MovementSystem

const Constants = preload("res://systems/player_controller/constants.gd")

var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0

func update(delta: float, input_map: Dictionary, node: Node2D) -> void:
	if delta <= 0:
		return

	# Handle rotation
	var rotation_input := _get_rotation_input(input_map)
	rotation += rotation_input * Constants.ROTATION_SPEED * delta
	rotation = _clamp_angle(rotation)
	node.rotation = rotation

	# Handle movement
	var movement_input := _get_movement_input(input_map)
	var acceleration := movement_input * Constants.ACCELERATION

	# Apply acceleration/deceleration
	if movement_input != 0:
		velocity = velocity.move_toward(
			Vector2(0, movement_input * Constants.SPEED),
			acceleration * delta
		)
	else:
		velocity = velocity.move_toward(
			Vector2.ZERO,
			Constants.DECELERATION * delta
		)

	# Apply velocity
	var movement := velocity * delta
	position += movement
	node.position = position

	# Clamp to screen boundaries
	_clamp_to_boundaries(node)

func _get_rotation_input(input_map: Dictionary) -> float:
	var input := 0.0
	if input_map[Constants.INPUT_ROTATE_LEFT]:
		input -= 1.0
	if input_map[Constants.INPUT_ROTATE_RIGHT]:
		input += 1.0
	return input

func _get_movement_input(input_map: Dictionary) -> float:
	var input := 0.0
	if input_map[Constants.INPUT_MOVE_FORWARD]:
		input += 1.0
	if input_map[Constants.INPUT_MOVE_BACKWARD]:
		input -= 1.0
	return input

func _clamp_angle(angle: float) -> float:
	# Normalize angle to [-PI, PI]
	angle = fmod(angle, TAU)
	if angle > PI:
		angle -= TAU
	elif angle < -PI:
		angle += TAU
	return angle

func _clamp_to_boundaries(node: Node2D) -> void:
	var half_width := Constants.screen_width * 0.5 - Constants.SCREEN_MARGIN
	var half_height := Constants.screen_height * 0.5 - Constants.SCREEN_MARGIN

	node.position.x = clamp(node.position.x, -half_width, half_width)
	node.position.y = clamp(node.position.y, -half_height, half_height)