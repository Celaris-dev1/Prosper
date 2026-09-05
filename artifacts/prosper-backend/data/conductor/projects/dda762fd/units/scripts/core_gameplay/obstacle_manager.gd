extends Node3D
## Spawns obstacles and orbs at intervals.

@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene
@export var spawn_interval: float = 2.0
@export var spawn_distance: float = 50.0
@export var lane_width: float = 10.0
@export var game_manager: Node

var _spawn_timer: float = 0.0

func _ready() -> void:
	if obstacle_scene == null:
		obstacle_scene = preload("res://scenes/obstacle.tscn")
	if orb_scene == null:
		orb_scene = preload("res://scenes/orb.tscn")

func _process(delta: float) -> void:
	_spawn_timer += delta
	if _spawn_timer >= spawn_interval:
		_spawn_timer = 0.0
		_spawn_obstacle()
		if randf() < 0.3:
			_spawn_orb()

func _spawn_obstacle() -> void:
	var obstacle = obstacle_scene.instantiate()
	obstacle.position = Vector3(randf_range(-lane_width, lane_width), 0, -spawn_distance)
	add_child(obstacle)
	if game_manager:
		obstacle.obstacle_hit.connect(game_manager.on_obstacle_hit)

func _spawn_orb() -> void:
	var orb = orb_scene.instantiate()
	orb.position = Vector3(randf_range(-lane_width, lane_width), 1, -spawn_distance)
	add_child(orb)
	if game_manager:
		orb.orb_collected.connect(game_manager.add_score.bind(game_manager.score_per_orb))