class_name GameManager
extends Node

signal game_over
signal score_updated(new_score: int)

@export var win_score: int = 100
@export var spawn_interval: float = 2.0
@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene

var score: int = 0
var player: Player

@onready var spawn_timer: Timer = $SpawnTimer

func _ready() -> void:
	player = get_node("../Player")
	player.score_changed.connect(_on_score_changed)
	player.game_over.connect(_on_game_over)
	
	spawn_timer.wait_time = spawn_interval
	spawn_timer.timeout.connect(_spawn_obstacle)
	spawn_timer.start()

func _on_score_changed(new_score: int) -> void:
	score = new_score
	score_updated.emit(score)
	if score >= win_score:
		_win()

func _on_game_over() -> void:
	game_over.emit()
	get_tree().paused = true

func _win() -> void:
	game_over.emit()
	get_tree().paused = true

func _spawn_obstacle() -> void:
	if obstacle_scene:
		var obstacle = obstacle_scene.instantiate()
		# Place ahead of player in the tunnel
		var player_pos = player.global_position
		obstacle.global_position = Vector3(
			randf_range(-5.0, 5.0),
			randf_range(-3.0, 3.0),
			player_pos.z - 50.0
		)
		get_parent().add_child(obstacle)
	
	# Also spawn an orb occasionally
	if orb_scene and randf() < 0.3:
		var orb = orb_scene.instantiate()
		var player_pos = player.global_position
		orb.global_position = Vector3(
			randf_range(-5.0, 5.0),
			randf_range(-3.0, 3.0),
			player_pos.z - 40.0
		)
		get_parent().add_child(orb)