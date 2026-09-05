extends Node

const Obstacle = preload("res://scripts/core_gameplay/obstacle.gd")
const Orb = preload("res://scripts/core_gameplay/orb.gd")
const Player = preload("res://scripts/core_gameplay/player.gd")
signal score_changed(new_score: int)
signal game_over

var score: int = 0
var is_game_over: bool = false

@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene
@export var spawn_interval: float = 2.0
@export var spawn_distance: float = 50.0

var player: Player
var spawn_timer: Timer

func _ready() -> void:
	player = get_tree().get_first_node_in_group("player")
	if player == null:
		push_error("Player not found in group 'player'")
		return

	spawn_timer = Timer.new()
	spawn_timer.wait_time = spawn_interval
	spawn_timer.timeout.connect(_on_spawn_timer_timeout)
	add_child(spawn_timer)
	spawn_timer.start()

func _on_spawn_timer_timeout() -> void:
	if is_game_over:
		return

	var scene = obstacle_scene if randf() < 0.7 else orb_scene
	var instance = scene.instantiate()
	var player_pos = player.global_position
	var spawn_pos = Vector3(
		player_pos.x + randf_range(-3.0, 3.0),
		player_pos.y,
		player_pos.z - spawn_distance
	)
	instance.global_position = spawn_pos
	get_tree().current_scene.add_child(instance)

	if instance is Obstacle:
		instance.hit_player.connect(_on_obstacle_hit)
	elif instance is Orb:
		instance.collected.connect(_on_orb_collected)

func _on_obstacle_hit() -> void:
	_game_over()

func _on_orb_collected() -> void:
	score += 10
	score_changed.emit(score)

func _game_over() -> void:
	is_game_over = true
	spawn_timer.stop()
	game_over.emit()
	# Additional game-over handling (e.g., UI) can be connected externally.