extends Node

const ObstacleManager = preload("res://scripts/scripts/obstacle_manager.gd")
const Player = preload("res://scripts/scripts/player.gd")
signal game_started
signal game_over
signal score_updated(new_score: int)

@export var player: Player
@export var obstacle_manager: ObstacleManager

var is_game_running: bool = false
var current_score: int = 0

func _ready() -> void:
	if player:
		player.score_changed.connect(_on_score_changed)
		player.game_over.connect(_on_game_over)

func start_game() -> void:
	is_game_running = true
	current_score = 0
	score_updated.emit(current_score)
	game_started.emit()
	# Reset player position and state
	if player:
		player.global_position = Vector3.ZERO
		player.is_alive = true
		player.show()
		player.set_physics_process(true)
	# Clear existing obstacles
	if obstacle_manager:
		for child in obstacle_manager.get_children():
			child.queue_free()

func _on_score_changed(new_score: int) -> void:
	current_score = new_score
	score_updated.emit(current_score)

func _on_game_over() -> void:
	is_game_running = false
	game_over.emit()