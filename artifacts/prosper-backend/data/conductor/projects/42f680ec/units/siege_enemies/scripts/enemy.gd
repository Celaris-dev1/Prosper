extends CharacterBody2D

class_name Enemy

@export var speed: float = 100.0
@export var health: int = 100
@export var damage: int = 20
@export var target_position: Vector2 = Vector2.ZERO
@export var is_active: bool = false

var path: Array[Vector2] = []
var current_path_index: int = 0
var pathfinding: EnemyPathfinding
var spawner: EnemySpawner

func _ready():
	if not pathfinding:
		pathfinding = EnemyPathfinding.new()
	if not spawner:
		spawner = get_parent() as EnemySpawner
		if spawner:
			spawner.register_enemy(self)

func _physics_process(delta: float):
	if not is_active or path.is_empty():
		return

	var target = path[current_path_index]
	var direction = (target - global_position).normalized()
	velocity = direction * speed
	move_and_slide()

	if global_position.distance_to(target) < 5.0:
		current_path_index += 1
		if current_path_index >= path.size():
			queue_free()
			if spawner:
				spawner.unregister_enemy(self)

func take_damage(amount: int):
	health -= amount
	if health <= 0:
		queue_free()
		if spawner:
			spawner.unregister_enemy(self)

func set_path(new_path: Array[Vector2]):
	path = new_path
	current_path_index = 0
	is_active = true

func set_target(new_target: Vector2):
	target_position = new_target
	is_active = true