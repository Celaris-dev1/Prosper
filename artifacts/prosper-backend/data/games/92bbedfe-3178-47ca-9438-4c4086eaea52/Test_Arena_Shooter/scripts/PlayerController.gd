extends CharacterBody3D

signal player_joined()
signal player_left()

@export var move_speed: float = 5.0
@export var jump_velocity: float = 5.0

var character: Node
var camera: Camera3D
var is_firing: bool = false
var last_fire_time: float = 0.0

func _ready():
	character = self
	camera = $Camera3D
	get_tree().get_root().connect("tree_entered", _on_tree_entered)

func _on_tree_entered():
	player_joined.emit()

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("fire_weapon"):
		is_firing = true
	elif event.is_action_released("fire_weapon"):
		is_firing = false

func _physics_process(delta: float) -> void:
	var input_direction = Vector3.ZERO
	
	if Input.is_action_pressed("move_forward"):
		input_direction.z -= 1
	if Input.is_action_pressed("move_backward"):
		input_direction.z += 1
	if Input.is_action_pressed("move_left"):
		input_direction.x -= 1
	if Input.is_action_pressed("move_right"):
		input_direction.x += 1
	
	input_direction = input_direction.normalized()
	
	if input_direction:
		velocity.x = input_direction.x * move_speed
		velocity.z = input_direction.z * move_speed
	else:
		velocity.x = lerp(velocity.x, 0, 0.1)
		velocity.z = lerp(velocity.z, 0, 0.1)
	
	velocity.y -= 9.8 * delta
	
	move_and_slide()
	
	if is_firing and Time.get_ticks_msec() / 1000.0 - last_fire_time >= Config.WEAPON_COOLDOWN:
		last_fire_time = Time.get_ticks_msec() / 1000.0
		fire_weapon()

func fire_weapon() -> void:
	var origin = camera.global_position
	var direction = camera.global_transform.basis.z * -1
	WeaponManager.fire_weapon(self, origin, direction)

func take_damage(amount: float) -> void:
	pass

func set_attribute(key: String, value: Variant) -> void:
	set(key, value)

func get_attribute(key: String) -> Variant:
	return get(key)