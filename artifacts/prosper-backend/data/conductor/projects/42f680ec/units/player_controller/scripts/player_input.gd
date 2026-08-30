extends Node

## PlayerInput.gd - Handles all input processing for the player.
## Exports input actions and validates input states.

signal move_input_changed(direction: Vector2)
signal shoot_pressed
signal repair_pressed
signal interact_pressed

@export var move_speed: float = 200.0
@export var rotation_speed: float = 10.0
@export var shoot_cooldown: float = 0.5
@export var repair_cooldown: float = 1.0

var _can_shoot: bool = true
var _can_repair: bool = true
var _input_buffer: Vector2 = Vector2.ZERO
var _is_input_enabled: bool = true

func _ready() -> void:
	_process_mode = Node.PROCESS_MODE_ALWAYS

func _process(delta: float) -> void:
	if not _is_input_enabled:
		return
	_process_input(delta)

func _process_input(delta: float) -> void:
	var direction: Vector2 = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	if direction.length() > 0:
		_input_buffer = direction.normalized()
	else:
		_input_buffer = Vector2.ZERO
	move_input_changed.emit(_input_buffer)

	if Input.is_action_just_pressed("shoot") and _can_shoot:
		shoot_pressed.emit()
		_can_shoot = false
		get_tree().create_timer(shoot_cooldown).timeout.connect(_on_shoot_cooldown_end)

	if Input.is_action_just_pressed("repair") and _can_repair:
		repair_pressed.emit()
		_can_repair = false
		get_tree().create_timer(repair_cooldown).timeout.connect(_on_repair_cooldown_end)

	if Input.is_action_just_pressed("interact"):
		interact_pressed.emit()

func enable_input() -> void:
	_is_input_enabled = true

func disable_input() -> void:
	_is_input_enabled = false

func _on_shoot_cooldown_end() -> void:
	_can_shoot = true

func _on_repair_cooldown_end() -> void:
	_can_repair = true