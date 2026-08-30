extends Node2D

@onready var _input: PlayerInput = $PlayerInput
var _velocity: Vector2 = Vector2.ZERO
var _screen_size: Vector2 = Vector2.ZERO

func _ready() -> void:
	_screen_size = get_viewport_rect().size
	_input.input_updated.connect(_on_input_updated)

func _process(delta: float) -> void:
	if !_input.enabled:
		return

	# Apply acceleration
	var direction: Vector2 = _input.get_buffered_input()
	if direction.length() > 0:
		_velocity += direction * PlayerConstants.ACCELERATION * delta
	else:
		# Apply deceleration
		_velocity = _velocity.move_toward(Vector2.ZERO, PlayerConstants.DECELERATION * delta)

	# Clamp to max speed
	_velocity = _velocity.clamped(PlayerConstants.MAX_SPEED)

	# Apply movement
	position += _velocity * delta

	# Clamp to screen edges
	_clamp_to_screen()

func _on_input_updated(direction: Vector2) -> void:
	pass  # Input is handled in _process

func _clamp_to_screen() -> void:
	var margin: float = PlayerConstants.SCREEN_MARGIN
	var half_size: Vector2 = Vector2(margin, margin)
	var min_pos: Vector2 = half_size
	var max_pos: Vector2 = _screen_size - half_size

	position.x = clamp(position.x, min_pos.x, max_pos.x)
	position.y = clamp(position.y, min_pos.y, max_pos.y)