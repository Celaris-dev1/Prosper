extends Node3D

@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene
@export var spawn_interval: float = 2.0
@export var obstacle_speed: float = 20.0
@export var spawn_distance: float = 50.0
@export var despawn_distance: float = -10.0
@export var max_obstacles: int = 10

var spawn_timer: float = 0.0
var obstacles: Array[Node3D] = []

func _ready() -> void:
	# Preload scenes if not set
	if not obstacle_scene:
		obstacle_scene = preload("res://scenes/obstacle.tscn")
	if not orb_scene:
		orb_scene = preload("res://scenes/orb.tscn")

func _process(delta: float) -> void:
	spawn_timer += delta
	if spawn_timer >= spawn_interval:
		spawn_timer = 0.0
		_spawn_obstacle()
		_spawn_orb()
	# Move obstacles and orbs towards player (positive Z direction)
	for child in get_children():
		if child is Node3D:
			child.global_position.z += obstacle_speed * delta
			if child.global_position.z > despawn_distance:
				child.queue_free()

func _spawn_obstacle() -> void:
	if obstacles.size() >= max_obstacles:
		return
	var obstacle = obstacle_scene.instantiate()
	obstacle.global_position = Vector3(randf_range(-8.0, 8.0), randf_range(-5.0, 5.0), spawn_distance)
	add_child(obstacle)
	obstacles.append(obstacle)

func _spawn_orb() -> void:
	var orb = orb_scene.instantiate()
	orb.global_position = Vector3(randf_range(-8.0, 8.0), randf_range(-5.0, 5.0), spawn_distance)
	add_child(orb)