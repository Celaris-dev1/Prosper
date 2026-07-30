extends CharacterBody2D

enum State { IDLE, PATROL, CHASE, ATTACK }

@export var move_speed: float = 100.0
@export var detection_range: float = 400.0
@export var attack_range: float = 200.0

@onready var nav_agent: NavigationAgent2D = $NavAgent
@onready var sprite: Sprite2D = $Sprite
@onready var health_bar: ProgressBar = $HealthBar

var state: State = State.IDLE
var target: Node2D = null
var patrol_point: Vector2 = Vector2.ZERO
var max_health: float = 50.0
var current_health: float = 50.0
var last_attack_time: float = 0.0

func _ready() -> void:
	health_bar.max_value = max_health
	health_bar.value = current_health
	nav_agent.target_position = position

func _physics_process(delta: float) -> void:
	update_state_machine(delta)
	move_and_slide()

func update_state_machine(delta: float) -> void:
	match state:
		State.IDLE:
			idle_behavior(delta)
		State.PATROL:
			patrol_behavior(delta)
		State.CHASE:
			chase_behavior(delta)
		State.ATTACK:
			attack_behavior(delta)

func idle_behavior(_delta: float) -> void:
	if target and target.is_inside_tree():
		state = State.CHASE
	else:
		state = State.PATROL

func patrol_behavior(delta: float) -> void:
	if nav_agent.is_navigation_finished():
		patrol_point = Vector2(randf_range(0, 1280), randf_range(0, 720))
		nav_agent.target_position = patrol_point
	velocity = nav_agent.get_next_path_position() - position
	velocity = velocity.normalized() * move_speed

func chase_behavior(delta: float) -> void:
	if not target or not target.is_inside_tree():
		state = State.PATROL
		return
	
	var distance = global_position.distance_to(target.global_position)
	if distance <= attack_range:
		state = State.ATTACK
	else:
		nav_agent.target_position = target.global_position
		velocity = nav_agent.get_next_path_position() - position
		velocity = velocity.normalized() * move_speed
		sprite.rotation = velocity.angle()

func attack_behavior(delta: float) -> void:
	var time_since_last_attack = Time.get_ticks_msec() / 1000.0 - last_attack_time
	if time_since_last_attack >= 1.0:
		target.take_damage(10)
		last_attack_time = Time.get_ticks_msec() / 1000.0
		velocity = Vector2.ZERO

func take_damage(amount: float) -> void:
	current_health -= amount
	health_bar.value = current_health
	if current_health <= 0:
		die()

func die() -> void:
	GameManager.enemy_killed()
	queue_free()