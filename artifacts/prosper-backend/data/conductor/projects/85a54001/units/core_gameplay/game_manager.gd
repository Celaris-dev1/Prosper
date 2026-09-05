class_name GameManager
extends Node

@export var player_scene: PackedScene
@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene
@export var spawn_interval: float = 2.0
@export var obstacle_spawn_chance: float = 0.7
@export var score_per_orb: int = 10
@export var win_score: int = 100
@export var lose_time: float = 60.0

var score: int = 0
var time_left: float = 0.0
var game_over: bool = false

var player: Player

func _ready() -> void:
	time_left = lose_time
	if player_scene:
		player = player_scene.instantiate()
		add_child(player)
		player.hit_obstacle.connect(_on_player_hit_obstacle)
		player.collected_orb.connect(_on_player_collected_orb)
	# Start spawning
	$SpawnTimer.start(spawn_interval)

func _process(delta: float) -> void:
	if game_over:
		return
	time_left -= delta
	if time_left <= 0:
		_game_over(false)

func _on_SpawnTimer_timeout() -> void:
	if game_over:
		return
	if randf() < obstacle_spawn_chance:
		_spawn_obstacle()
	else:
		_spawn_orb()
	$SpawnTimer.start(spawn_interval)

func _spawn_obstacle() -> void:
	if obstacle_scene and player:
		var obstacle = obstacle_scene.instantiate()
		var x = randf_range(-5, 5)
		var y = randf_range(-3, 3)
		obstacle.global_position = player.global_position + Vector3(x, y, -20)
		add_child(obstacle)

func _spawn_orb() -> void:
	if orb_scene and player:
		var orb = orb_scene.instantiate()
		var x = randf_range(-5, 5)
		var y = randf_range(-3, 3)
		orb.global_position = player.global_position + Vector3(x, y, -20)
		add_child(orb)

func _on_player_hit_obstacle() -> void:
	_game_over(true)

func _on_player_collected_orb() -> void:
	score += score_per_orb
	if score >= win_score:
		_game_over(false)

func _game_over(won: bool) -> void:
	if game_over:
		return
	game_over = true
	# Emit signal or handle UI
	print("Game over: ", "Win" if won else "Lose")