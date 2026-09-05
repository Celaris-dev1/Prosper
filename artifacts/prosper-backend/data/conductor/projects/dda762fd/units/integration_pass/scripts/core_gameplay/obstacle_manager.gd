class_name ObstacleManager
extends Node

@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene
@export var spawn_interval: float = 2.0
@export var obstacle_count: int = 5
@export var orb_count: int = 3

var _spawn_timer: float = 0.0

func _ready() -> void:
	_spawn_timer = spawn_interval

func _process(delta: float) -> void:
	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		_spawn_obstacles()
		_spawn_orbs()
		_spawn_timer = spawn_interval

func _spawn_obstacles() -> void:
	if obstacle_scene == null:
		return
	for i in range(obstacle_count):
		var obstacle = obstacle_scene.instantiate()
		var angle = randf() * TAU
		var radius = randf_range(5.0, 10.0)
		obstacle.position = Vector3(cos(angle) * radius, randf_range(-2.0, 2.0), sin(angle) * radius)
		add_child(obstacle)

func _spawn_orbs() -> void:
	if orb_scene == null:
		return
	for i in range(orb_count):
		var orb = orb_scene.instantiate()
		var angle = randf() * TAU
		var radius = randf_range(3.0, 8.0)
		orb.position = Vector3(cos(angle) * radius, randf_range(-1.0, 1.0), sin(angle) * radius)
		add_child(orb)