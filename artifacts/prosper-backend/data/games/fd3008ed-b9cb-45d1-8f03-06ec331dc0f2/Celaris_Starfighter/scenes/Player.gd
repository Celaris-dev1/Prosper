extends CharacterBody3D
class_name PlayerShip

signal health_changed(current_hp: int, max_hp: int)
signal ammo_changed(current_ammo: int, max_ammo: int)

enum State { IDLE, THRUST, BOOST }

@export var move_speed: float = 20.0
@export var turn_speed: float = 3.0
@export var boost_speed: float = 40.0
@export var acceleration: float = 10.0
@export var friction: float = 5.0

var current_state: State = State.IDLE
var current_hp: int = 100
var max_hp: int = 100
var last_shot_time: float = 0.0
var bullet_scene: PackedScene = preload("res://scenes/Weapons/Bullet.tscn")

var _velocity: Vector3 = Vector3.ZERO
var _camera: Camera3D
var _mesh: MeshInstance3D

func _ready() -> void:
	_camera = $Camera3D
	_mesh = $MeshInstance3D
	max_hp = 100
	current_hp = 100
	emit_signal("health_changed", current_hp, max_hp)

func configure_ship(stats: Resource) -> void:
	if stats is ShipStats:
		move_speed = stats.speed
		turn_speed = stats.turn_speed
		max_hp = stats.max_health
		current_hp = max_hp
		emit_signal("health_changed", current_hp, max_hp)
		_mesh.material_override.albedo_color = stats.color if stats.has_method("get_color") else Color.BLUE

func _physics_process(delta: float) -> void:
	if not is_instance_valid($Camera3D): return
	
	_handle_input(delta)
	_handle_movement(delta)
	move_and_slide()

func _handle_input(delta: float) -> void:
	var input_dir = Input.get_vector("move_left", "move_right", "move_forward", "move_backward")
	input_dir = input_dir.normalized()
	
	if input_dir.length() > 0:
		var target_rotation = input_dir.angle()
		rotate_y(toward(rotation.y, target_rotation, turn_speed * delta))
	
	if Input.is_action_pressed("boost"):
		current_state = State.BOOST
	else:
		current_state = State.THRUST if input_dir.length() > 0 else State.IDLE

func _handle_movement(delta: float) -> void:
	var speed = move_speed
	if current_state == State.BOOST:
		speed *= 2.5
	
	_velocity = _velocity.lerp(input_dir * speed, acceleration * delta)
	
	# Apply velocity relative to rotation
	var forward = transform.basis.z * -1
	var right = transform.basis.x
	var vel_world = (right * _velocity.x + forward * _velocity.y).normalized() * speed
	
	global_position += vel_world * delta

func _process(delta: float) -> void:
	if Input.is_action_just_pressed("shoot"):
		_shoot()

func _shoot() -> void:
	var now = Time.get_ticks_msec() / 1000.0
	if now - last_shot_time >= 0.2: # Fire rate limit
		last_shot_time = now
		
		var bullet = bullet_scene.instantiate()
		bullet.global_position = global_position + Vector3(0, 0, 2)
		bullet.rotation = rotation
		get_tree().current_scene.add_child(bullet)
		
		# Add velocity to bullet
		bullet.velocity = -global_transform.basis.z * 50.0