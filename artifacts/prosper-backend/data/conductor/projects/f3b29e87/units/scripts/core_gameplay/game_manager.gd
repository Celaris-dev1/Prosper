class_name GameManager
extends Node

## Core gameplay loop: spawns obstacles and energy orbs, tracks the
## score, and resolves win/lose conditions.
##
## Win condition: survive until `game_duration` seconds elapse.
## Lose condition: the player collides with an obstacle.

const EnergyOrb = preload("res://scripts/core_gameplay/energy_orb.gd")
const Obstacle = preload("res://scripts/core_gameplay/obstacle.gd")
const PlayerShip = preload("res://scripts/core_gameplay/player.gd")
signal score_changed(new_score: int)
signal game_over(final_score: int, won: bool)

@export var player_scene: PackedScene
@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene

@export var spawn_interval: float = 1.5
@export var spawn_distance: float = -60.0
@export var despawn_z: float = 12.0
@export var game_duration: float = 60.0
@export var orb_score: int = 10
@export var orb_spawn_chance: float = 0.5
@export var spawn_x_range: Vector2 = Vector2(-6.0, 6.0)
@export var spawn_y_range: Vector2 = Vector2(-4.0, 4.0)

var score: int = 0
var time_remaining: float = 0.0

var _player: PlayerShip
var _spawn_timer: float = 0.0
var _running: bool = false


func _ready() -> void:
	time_remaining = game_duration
	_spawn_timer = spawn_interval
	_running = true
	_spawn_player()


func _process(delta: float) -> void:
	if not _running or _player == null:
		return
	time_remaining -= delta
	if time_remaining <= 0.0:
		_finish(true)
		return
	_spawn_timer -= delta
	if _spawn_timer <= 0.0:
		_spawn_timer = spawn_interval
		_spawn_obstacle()
		if randf() < orb_spawn_chance:
			_spawn_orb()
	_cleanup_past_objects()


func _spawn_player() -> void:
	if player_scene == null:
		return
	_player = player_scene.instantiate()
	add_child(_player)
	_player.died.connect(_on_player_died)


func _spawn_obstacle() -> void:
	if obstacle_scene == null:
		return
	var obstacle := obstacle_scene.instantiate()
	add_child(obstacle)
	obstacle.global_position = Vector3(
		randf_range(spawn_x_range.x, spawn_x_range.y),
		randf_range(spawn_y_range.x, spawn_y_range.y),
		spawn_distance
	)


func _spawn_orb() -> void:
	if orb_scene == null:
		return
	var orb := orb_scene.instantiate()
	add_child(orb)
	orb.collected.connect(_on_orb_collected)
	orb.global_position = Vector3(
		randf_range(spawn_x_range.x, spawn_x_range.y),
		randf_range(spawn_y_range.x, spawn_y_range.y),
		spawn_distance
	)


func _on_orb_collected() -> void:
	score += orb_score
	score_changed.emit(score)


func _on_player_died() -> void:
	_finish(false)


func _finish(won: bool) -> void:
	if not _running:
		return
	_running = false
	game_over.emit(score, won)


func _cleanup_past_objects() -> void:
	for child in get_children():
		if child is Obstacle or child is EnergyOrb:
			if child.global_position.z > despawn_z:
				child.queue_free()