extends CharacterBody2D

## PlayerController - Main player controller that coordinates input, physics, and state.
## Handles WASD movement, screen boundary clamping, and invincibility frames.

@onready var _sprite: Sprite2D = $Sprite2D
@onready var _collision_shape: CollisionShape2D = $CollisionShape2D

# Component references
var _input: PlayerInput
var _physics: PlayerPhysics
var _state: PlayerState

# Configuration
@export var initial_position: Vector2 = Vector2(960, 540)

func _ready() -> void:
	# Initialize components
	_input = PlayerInput.new()
	_physics = PlayerPhysics.new()
	_state = PlayerState.new()

	# Set up initial state
	_physics.set_position(initial_position)
	position = initial_position

	# Connect signals
	_state.health_changed.connect(_on_health_changed)
	_state.invincibility_started.connect(_on_invincibility_started)
	_state.invincibility_ended.connect(_on_invincibility_ended)
	_state.died.connect(_on_died)
	_input.input_device_changed.connect(_on_input_device_changed)

	# Set up screen bounds
	var viewport_size = get_viewport_rect().size
	_physics.set_screen_bounds(Rect2(0, 0, viewport_size.x, viewport_size.y))

func _process(delta: float) -> void:
	# Process input
	_input.process_input()

	# Update physics
	var input_vector = _input.get_movement_vector()
	_physics.update_physics(input_vector, delta, get_viewport_rect().size)

	# Update position from physics
	position = _physics.get_position()

	# Update rotation to face movement direction
	if input_vector.length() > 0.5:
		rotation = input_vector.angle()

	# Process state
	_state.process_state(delta)

	# Update visual feedback for invincibility
	_update_invincibility_visuals()

func _physics_process(delta: float) -> void:
	# Additional physics processing if needed
	pass

## Handle screen resize
func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_SIZE_CHANGED:
		var new_size = Vector2(get_viewport_rect().size.x, get_viewport_rect().size.y)
		_physics.set_screen_bounds(Rect2(0, 0, new_size.x, new_size.y))

## Take damage
func take_damage(amount: int) -> bool:
	return _state.take_damage(amount)

## Heal the player
func heal(amount: int) -> bool:
	return _state.heal(amount)

## Get current health
func get_health() -> int:
	return _state.get_health()

## Get max health
func get_max_health() -> int:
	return _state.max_health

## Check if player is alive
func is_alive() -> bool:
	return _state.is_alive()

## Check if player is invincible
func is_invincible() -> bool:
	return _state.is_invincible()

## Respawn the player
func respawn() -> void:
	_state.respawn()
	_physics.set_position(initial_position)
	position = initial_position

## Set active state
func set_active(active: bool) -> void:
	_input.set_active(active)

## Signal handlers
func _on_health_changed(new_health: int, max_health: int) -> void:
	pass # Can be connected to UI in the main game

func _on_invincibility_started() -> void:
	pass # Visual/audio feedback can be added here

func _on_invincibility_ended() -> void:
	pass # Visual/audio feedback can be added here

func _on_died() -> void:
	pass # Game over logic can be connected here

func _on_input_device_changed() -> void:
	pass # Can handle controller disconnect/reconnect

## Update visual feedback for invincibility
func _update_invincibility_visuals() -> void:
	if _state.is_invincible():
		# Flash the sprite during invincibility
		var alpha = 0.5 if sin(Time.get_ticks_msec() * 0.01) > 0 else 1.0
		_sprite.modulate.a = alpha
	else:
		_sprite.modulate.a = 1.0