extends CharacterBody2D

## Main player controller that coordinates input, physics, and state.
## Handles the complete player ship behavior including movement, collisions, and screen boundaries.

@onready var sprite: Sprite2D = $Sprite2D
@onready var collision_shape: CollisionShape2D = $CollisionShape2D

@export_group("Movement")
@export var move_speed: float = 300.0
@export var diagonal_compensation: float = 0.7071

@export_group("Physics")
@export var max_velocity: float = 400.0
@export var acceleration: float = 20.0
@export var friction: float = 15.0
@export var rotation_speed: float = 5.0

@export_group("Screen")
@export var screen_margin: float = 20.0

@export_group("State")
@export var max_health: int = 3
@export var invincibility_duration: float = 1.5

var input_handler: player_input
var physics_handler: player_physics
var state_handler: player_state

func _ready() -> void:
	# Initialize handlers
	input_handler = player_input.new()
	input_handler.move_speed = move_speed
	input_handler.diagonal_compensation = diagonal_compensation

	physics_handler = player_physics.new()
	physics_handler.max_velocity = max_velocity
	physics_handler.acceleration = acceleration
	physics_handler.friction = friction
	physics_handler.rotation_speed = rotation_speed
	physics_handler.screen_margin = screen_margin
	physics_handler.initialize(get_viewport_rect().size)

	state_handler = player_state.new()
	state_handler.max_health = max_health
	state_handler.invincibility_duration = invincibility_duration

	# Connect signals
	state_handler.health_changed.connect(_on_health_changed)
	state_handler.invincibility_started.connect(_on_invincibility_started)
	state_handler.invincibility_ended.connect(_on_invincibility_ended)
	state_handler.player_died.connect(_on_player_died)

	# Set up input map
	_setup_input_map()

func _setup_input_map() -> void:
	# Keyboard inputs
	InputMap.add_action("move_up")
	InputMap.action_add_event("move_up", EventKey.new().set_keycode(KEY_W))
	InputMap.add_action("move_down")
	InputMap.action_add_event("move_down", EventKey.new().set_keycode(KEY_S))
	InputMap.add_action("move_left")
	InputMap.action_add_event("move_left", EventKey.new().set_keycode(KEY_A))
	InputMap.add_action("move_right")
	InputMap.action_add_event("move_right", EventKey.new().set_keycode(KEY_D))

func _physics_process(delta: float) -> void:
	if not is_instance_valid(input_handler) or not is_instance_valid(physics_handler):
		return

	# Process input
	input_handler.process_input()

	# Update physics
	var input_vector: Vector2 = input_handler.get_input_vector()
	physics_handler.update_physics(input_vector, delta, move_speed)

	# Update position and rotation from physics
	position = physics_handler.get_position()
	rotation = physics_handler.get_rotation()

	# Update visual state based on invincibility
	if state_handler.get_is_invincible():
		sprite.modulate = Color(1, 1, 1, 0.5)
	else:
		sprite.modulate = Color(1, 1, 1, 1)

func _process(delta: float) -> void:
	if is_instance_valid(state_handler):
		state_handler.update(delta)

func _on_health_changed(new_health: int) -> void:
	pass  # Can be connected to UI or other systems

func _on_invincibility_started() -> void:
	pass  # Visual/audio feedback can be added here

func _on_invincibility_ended() -> void:
	pass  # Visual/audio feedback can be added here

func _on_player_died() -> void:
	queue_free()

## Public method to apply damage to the player
func take_damage(amount: int = 1) -> void:
	if is_instance_valid(state_handler):
		state_handler.take_damage(amount)

## Public method to heal the player
func heal(amount: int = 1) -> void:
	if is_instance_valid(state_handler):
		state_handler.heal(amount)

## Public method to add score
func add_score(points: int) -> void:
	if is_instance_valid(state_handler):
		state_handler.add_score(points)

## Resets the player to initial state
func reset() -> void:
	if is_instance_valid(physics_handler):
		physics_handler.reset()
	if is_instance_valid(state_handler):
		state_handler.reset()
	position = get_viewport_rect().size / 2.0
	rotation = 0.0

func _notification(what: int) -> void:
	if what == NOTIFICATION_PARENTED:
		if get_parent() != null and get_parent().get_viewport() != null:
			physics_handler.set_screen_size(get_parent().get_viewport().size)
	elif what == NOTIFICATION_UNPARENTED:
		# Clean up handlers when removed from scene tree
		if is_instance_valid(input_handler):
			input_handler = null
		if is_instance_valid(physics_handler):
			physics_handler = null
		if is_instance_valid(state_handler):
			state_handler = null