extends RefCounted
class_name PlayerMovement

const Constants = preload("res://scripts/player_controller/player_constants.gd")

var velocity: Vector2 = Vector2.ZERO
var position: Vector2 = Vector2.ZERO
var rotation: float = 0.0
var screen_size: Vector2 = Vector2.ZERO

func _init(screen_size_vec: Vector2) -> void:
	screen_size = screen_size_vec

func update(delta: float, input_vector: Vector2) -> void:
	if input_vector.length() == 0:
		# Decelerate when no input
		velocity = velocity.move_toward(Vector2.ZERO, Constants.DECELERATION * delta)
	else:
		# Accelerate in input direction
		var target_velocity: Vector2 = input_vector * Constants.MAX_SPEED
		velocity = velocity.move_toward(target_velocity, Constants.ACCELERATION * delta)

	# Update position
	position += velocity * delta

	# Update rotation to face movement direction
	if velocity.length() > 0.1:
		rotation = velocity.angle()

	# Clamp to screen edges
	_clamp_to_screen()

func _clamp_to_screen() -> void:
	var half_size: Vector2 = Vector2(16.0, 16.0)  # Approximate player sprite size
	var min_pos: Vector2 = half_size + Vector2(Constants.SCREEN_MARGIN, Constants.SCREEN_MARGIN)
	var max_pos: Vector2 = screen_size - half_size - Vector2(Constants.SCREEN_MARGIN, Constants.SCREEN_MARGIN)

	position.x = clamp(position.x, min_pos.x, max_pos.x)
	position.y = clamp(position.y, min_pos.y, max_pos.y)