extends Node

class_name EnemySpawner

const Enemy = preload("res://scripts/enemy_system/enemy.gd")
signal enemy_spawned(enemy: Enemy)
signal spawn_failed(reason: String)

@export var enemy_scene: PackedScene
@export var spawn_area: Area2D
@export var max_enemies: int = 10
@export var min_spawn_distance: float = 100.0
@export var spawn_cooldown: float = 1.0

var current_enemies: int = 0
var can_spawn: bool = true
var spawn_timer: float = 0.0
var player: Node2D

func _ready():
	player = get_tree().get_first_node_in_group("player")
	if not spawn_area:
		spawn_area = $SpawnArea if has_node("SpawnArea") else null
	if not spawn_area:
		spawn_failed.emit("No spawn area defined")
	if not enemy_scene:
		spawn_failed.emit("No enemy scene defined")

func _process(delta: float):
	if not can_spawn:
		spawn_timer += delta
		if spawn_timer >= spawn_cooldown:
			can_spawn = true
			spawn_timer = 0.0

func try_spawn() -> bool:
	if not can_spawn or current_enemies >= max_enemies or not enemy_scene or not spawn_area:
		return false

	var spawn_pos = _get_valid_spawn_position()
	if spawn_pos == null:
		spawn_failed.emit("No valid spawn position found")
		return false

	var new_enemy = enemy_scene.instantiate()
	if not new_enemy:
		spawn_failed.emit("Failed to instantiate enemy")
		return false

	spawn_area.add_child(new_enemy)
	new_enemy.global_position = spawn_pos
	current_enemies += 1
	can_spawn = false
	enemy_spawned.emit(new_enemy)
	return true

func _get_valid_spawn_position() -> Vector2:
	var attempts = 0
	var max_attempts = 20
	var spawn_rect = spawn_area.get_rect()

	while attempts < max_attempts:
		var pos = Vector2(
			randf_range(spawn_rect.position.x, spawn_rect.end.x),
			randf_range(spawn_rect.position.y, spawn_rect.end.y)
		)
		if _is_position_valid(pos):
			return pos
		attempts += 1
	return null

func _is_position_valid(position: Vector2) -> bool:
	if not player:
		return true
	var distance_to_player = position.distance_to(player.global_position)
	if distance_to_player < min_spawn_distance:
		return false

	var space_state = get_world_2d().direct_space_state
	var query = Physics2DSpaceQueryParameters2D.new()
	query.set_shape(CircleShape2D.new())
	query.shape.radius = 30.0
	query.position = position
	query.exclude = [spawn_area]
	var results = space_state.intersect_shape(query)
	return results.is_empty()

func register_enemy_death():
	current_enemies = max(0, current_enemies - 1)