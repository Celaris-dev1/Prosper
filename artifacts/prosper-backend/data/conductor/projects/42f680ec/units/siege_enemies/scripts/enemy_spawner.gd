extends Node2D

class_name EnemySpawner

@export var enemy_scene: PackedScene
@export var spawn_points: Array[Vector2] = []
@export var wave_interval: float = 5.0
@export var enemies_per_wave: int = 3
@export var max_enemies: int = 20

var active_enemies: Array[Enemy] = []
var spawn_timer: float = 0.0
var current_wave: int = 0
var pathfinding: EnemyPathfinding

func _ready():
	pathfinding = EnemyPathfinding.new()
	spawn_timer = wave_interval
	spawn_wave()

func _process(delta: float):
	spawn_timer -= delta
	if spawn_timer <= 0:
		spawn_wave()
		spawn_timer = wave_interval

func spawn_wave():
	if active_enemies.size() >= max_enemies:
		return

	var enemies_to_spawn = min(enemies_per_wave, max_enemies - active_enemies.size())
	for i in range(enemies_to_spawn):
		spawn_enemy()

	current_wave += 1

func spawn_enemy():
	if spawn_points.is_empty() or not enemy_scene:
		return

	var spawn_pos = spawn_points[randi() % spawn_points.size()]
	if is_position_blocked(spawn_pos):
		return

	var enemy = enemy_scene.instantiate() as Enemy
	enemy.global_position = spawn_pos
	enemy.spawner = self
	add_child(enemy)
	active_enemies.append(enemy)

	var target = get_random_target_position()
	var path = pathfinding.find_path(enemy.global_position, target)
	if path.size() > 0:
		enemy.set_path(path)
	else:
		enemy.queue_free()
		active_enemies.remove_at(active_enemies.size() - 1)

func is_position_blocked(position: Vector2) -> bool:
	for enemy in active_enemies:
		if enemy.global_position.distance_to(position) < 32.0:
			return true
	return false

func get_random_target_position() -> Vector2:
	return Vector2(randi_range(100, 500), randi_range(100, 500))

func register_enemy(enemy: Enemy):
	if not active_enemies.has(enemy):
		active_enemies.append(enemy)

func unregister_enemy(enemy: Enemy):
	if active_enemies.has(enemy):
		active_enemies.erase(enemy)