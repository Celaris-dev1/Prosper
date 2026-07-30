extends CharacterBody2D

@export var move_speed: float = 200.0
@export var rot_speed: float = 3.0

@onready var sprite: Sprite2D = $Sprite
@onready var weapon_node: Marker2D = $WeaponNode
@onready var health_bar: ProgressBar = $HealthBar

var max_health: float = 100.0
var current_health: float = 100.0
var last_shot_time: float = 0.0
var weapon_config: WeaponConfig = null

func _ready() -> void:
	health_bar.max_value = max_health
	health_bar.value = current_health
	weapon_config = preload("res://scripts/WeaponConfig.tres") # Default resource

func _physics_process(delta: float) -> void:
	handle_movement(delta)
	handle_shooting(delta)
	move_and_slide()

func handle_movement(delta: float) -> void:
	var input_dir := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	
	if input_dir.length() > 0:
		position += input_dir * move_speed * delta
		rotation = input_dir.angle()
		
	velocity = input_dir * move_speed

func handle_shooting(delta: float) -> void:
	if Input.is_action_just_pressed("fire"):
		var time_since_last_shot = Time.get_ticks_msec() / 1000.0 - last_shot_time
		if time_since_last_shot >= weapon_config.fire_rate:
			fire_weapon()
			last_shot_time = Time.get_ticks_msec() / 1000.0

func fire_weapon() -> void:
	var projectile = preload("res://scenes/Ships/Projectile.tscn").instantiate()
	projectile.position = weapon_node.position
	projectile.rotation = rotation
	projectile.damage = weapon_config.damage
	projectile.speed = weapon_config.projectile_speed
	projectile.color = weapon_config.projectile_color
	get_tree().current_scene.add_child(projectile)

func take_damage(amount: float) -> void:
	current_health -= amount
	health_bar.value = current_health
	if current_health <= 0:
		die()

func die() -> void:
	GameManager.player_died.emit()
	queue_free()