extends CharacterBody2D

# Enums for State Machine
enum MovementState { IDLE, THRUST, BOOST }

# Exported Variables
@export var move_speed: float = 300.0
@export var rotation_speed: float = 3.0
@export var boost_speed: float = 600.0
@export var max_health: int = 100

# Internal State
var current_state: MovementState = MovementState.IDLE
var current_health: int = 100
var weapon_system: WeaponSystem

# Signals
signal health_changed(new_health: int)
signal state_changed(new_state: MovementState)

func _ready() -> void:
	current_health = max_health
	weapon_system = $WeaponSystem
	health_changed.emit(current_health)

func _physics_process(delta: float) -> void:
	handle_input(delta)
	move_and_slide()
	update_state_machine(delta)

func handle_input(delta: float) -> void:
	var input_vector := Vector2.ZERO
	
	if Input.is_action_pressed("move_up"):
		input_vector.y -= 1
	if Input.is_action_pressed("move_down"):
		input_vector.y += 1
	if Input.is_action_pressed("move_left"):
		input_vector.x -= 1
	if Input.is_action_pressed("move_right"):
		input_vector.x += 1
		
	if input_vector != Vector2.ZERO:
		input_vector = input_vector.normalized()
		velocity = velocity.move_toward(input_vector * move_speed, delta * 10.0)
		rotation = input_vector.angle()
	else:
		velocity = velocity.move_toward(Vector2.ZERO, delta * 10.0)

func update_state_machine(delta: float) -> void:
	var target_speed := move_speed
	
	if Input.is_action_pressed("boost"):
		target_speed = boost_speed
		current_state = MovementState.BOOST
	elif velocity.length() > 10:
		current_state = MovementState.THRUST
	else:
		current_state = MovementState.IDLE
		
	if current_state != state_changed:
		state_changed.emit(current_state)
	
	velocity = velocity.limit_length(target_speed)

func take_damage(amount: int) -> void:
	current_health -= amount
	health_changed.emit(current_health)
	
	if current_health <= 0:
		queue_free()
		GameManager.player_respawned.emit()

func fire_weapon() -> void:
	if weapon_system.can_fire():
		var dir := Vector2.RIGHT.rotated(rotation)
		weapon_system.fire(dir)