extends CharacterBody2D

## Main Player Controller
## Integrates input, physics, and state management

class_name PlayerController

@export var screen_bounds: Rect2 = Rect2(0, 0, 1024, 600)

@onready var _input_handler: PlayerInput = PlayerInput.new()
@onready var _physics_handler: PlayerPhysics = PlayerPhysics.new()
@onready var _state_handler: PlayerState = PlayerState.new()

func _ready() -> void:
	_physics_handler.set_screen_bounds(screen_bounds)
	_setup_input_actions()
	_connect_signals()

func _setup_input_actions() -> void:
	# Set up input map actions if not already defined
	if not InputMap.has_action("move_up"):
		var event := InputEventKey.new()
		event.keycode = KEY_W
		InputMap.add_action("move_up")
		InputMap.action_add_event("move_up", event)

	if not InputMap.has_action("move_down"):
		var event := InputEventKey.new()
		event.keycode = KEY_S
		InputMap.add_action("move_down")
		InputMap.action_add_event("move_down", event)

	if not InputMap.has_action("move_left"):
		var event := InputEventKey.new()
		event.keycode = KEY_A
		InputMap.add_action("move_left")
		InputMap.action_add_event("move_left", event)

	if not InputMap.has_action("move_right"):
		var event := InputEventKey.new()
		event.keycode = KEY_D
		InputMap.add_action("move_right")
		InputMap.action_add_event("move_right", event)

func _connect_signals() -> void:
	_state_handler.health_changed.connect(_on_health_changed)
	_state_handler.invincibility_started.connect(_on_invincibility_started)
	_state_handler.invincibility_ended.connect(_on_invincibility_ended)
	_state_handler.died.connect(_on_died)
	_input_handler.input_device_changed.connect(_on_input_device_changed)

func _physics_process(delta: float) -> void:
	if not _state_handler.is_alive():
		return

	# Get input and update physics
	var input_direction := _input_handler.get_input_direction(delta)
	_physics_handler.update_physics(input_direction, delta)

	# Update visual position
	position = _physics_handler.get_position()
	rotation = _physics_handler.get_rotation()

	# Update state
	_state_handler.update(delta)

func _on_health_changed(new_health: int, max_health: int) -> void:
	# Visual feedback can be added here
	pass

func _on_invincibility_started() -> void:
	# Visual feedback for invincibility
	modulate = Color(1, 1, 1, 0.5)
	await get_tree().create_timer(0.1, true).timeout
	modulate = Color(1, 1, 1, 1)
	await get_tree().create_timer(0.1, true).timeout
	# This will continue in _state_handler's timer

func _on_invincibility_ended() -> void:
	modulate = Color(1, 1, 1, 1)

func _on_died() -> void:
	visible = false
	# Additional death handling can be added here

func _on_input_device_changed(old_device, new_device) -> void:
	# Handle controller disconnect/reconnect
	pass

func take_damage(amount: int) -> bool:
	return _state_handler.take_damage(amount)

func heal(amount: int) -> void:
	_state_handler.heal(amount)

func respawn() -> void:
	_state_handler.respawn()
	visible = true
	_physics_handler.stop()
	position = screen_bounds.get_center()

# Public getters for other systems
func get_velocity() -> Vector2:
	return _physics_handler.get_velocity()

func get_health() -> int:
	return _state_handler.get_health()

func get_max_health() -> int:
	return _state_handler.get_max_health()

func is_invincible() -> bool:
	return _state_handler.is_invincible()

func is_alive() -> bool:
	return _state_handler.is_alive()