extends RefCounted
class_name PlayerMovement

const Constants = preload("res://systems/player_controller/constants.gd")

var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0
var screen_size: Vector2 = Vector2.ZERO

func _init(screen_size_vec: Vector2) -> void:
	screen_size = screen_size_vec

func update_movement(input_vector: Vector2, rotation_input: float, delta: float) -> void:
	# Apply rotation
	rotation += rotation_input * Constants.ROTATION_SPEED * delta

	# Calculate movement direction based on current rotation
	var direction := Vector2(1, 0).rotated(rotation)

	# Apply acceleration based on input
	if input_vector.length() > 0:
		velocity += direction * input_vector.y * Constants.ACCELERATION * delta
		# Strafe movement (left/right)
		var strafe_direction := Vector2(1, 0).rotated(rotation + PI/2)
		velocity += strafe_direction * input_vector.x * Constants.ACCELERATION * delta

	# Apply friction when no input
	if input_vector.length() == 0:
		var friction_factor = exp(-Constants.FRICTION * delta)
		velocity *= friction_factor

	# Clamp velocity to max speed
	if velocity.length() > Constants.SPEED:
		velocity = velocity.normalized() * Constants.SPEED

	# Update position
	position += velocity * delta

	# Clamp to screen boundaries with margin
	position.x = clamp(position.x, Constants.SCREEN_MARGIN, screen_size.x - Constants.SCREEN_MARGIN)
	position.y = clamp(position.y, Constants.SCREEN_MARGIN, screen_size.y - Constants.SCREEN_MARGIN)