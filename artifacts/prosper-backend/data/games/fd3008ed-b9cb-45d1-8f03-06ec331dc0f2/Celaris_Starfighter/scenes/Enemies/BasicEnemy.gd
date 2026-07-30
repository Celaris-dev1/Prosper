extends CharacterBody3D
class_name BasicEnemy

signal enemy_died(enemy_node: Node3D)

@export var max_health: int = 50
@export var speed: float = 10.0
@export var detection_range: float = 50.0

var current_health: int = 50
var nav_agent: NavigationAgent3D
var player_ref: Node3D

func _ready() -> void:
	current_health = max_health
	nav_agent = $NavigationAgent3D
	nav_agent.target_position = Vector3.ZERO
	
	# Find player
	var scene = get_tree().current_scene
	if scene:
		player_ref = scene.get_node_or_null("/root/Main/Player")

func _physics_process(delta: float) -> void:
	if not is_instance_valid(player_ref): return
	
	var distance = global_position.distance_to(player_ref.global_position)
	
	if distance < detection_range:
		nav_agent.target_position = player_ref.global_position
		var velocity = nav_agent.get_next_path_position() - global_position
		velocity.y = 0
		velocity = velocity.normalized() * speed
		velocity = velocity.lerp(velocity, 0.1)
		velocity = velocity.normalized() * speed
		velocity.y = 0
		set_velocity(velocity)
		move_and_slide()
	else:
		set_velocity(Vector3.ZERO)

func take_damage(amount: float) -> void:
	current_health -= amount
	if current_health <= 0:
		die()

func die() -> void:
	enemy_died.emit(self)
	GameManager.add_score(100)
	queue_free()