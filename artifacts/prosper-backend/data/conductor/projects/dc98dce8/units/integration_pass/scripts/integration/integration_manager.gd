extends Node

## Central manager for integration testing
## Coordinates cross-system interactions and provides test utilities

signal level_changed(new_level: int)
signal test_signal(signal_name: String)

@export var current_level: int = 0
@export var score: int = 0
@export var lives: int = 3
@export var max_lives: int = 3
@export var level_complete: bool = false

var test_world: Node2D
var test_hud: Control

func _ready():
	# Initialize references
	test_world = get_node("/root/TestWorld") if get_node("/root/TestWorld") else null
	test_hud = get_node("/root/TestHUD") if get_node("/root/TestHUD") else null

func request_level_change(new_level: int):
	current_level = new_level
	level_complete = false
	emit_signal("level_changed", new_level)

func simulate_coin_collection(value: int):
	score += value
	if test_hud:
		test_hud.emit_signal("score_updated", score)

func simulate_life_loss():
	if lives > 0:
		lives -= 1
	if test_hud:
		test_hud.emit_signal("lives_updated", lives)

func simulate_player_collect(coin: Node2D):
	coin.emit_signal("collected")
	coin.queue_free()

func simulate_player_hit(spike: Node2D):
	spike.emit_signal("hit_player")
	if lives > 0:
		lives -= 1
	if test_hud:
		test_hud.emit_signal("lives_updated", lives)

func simulate_player_enter(portal: Node2D):
	portal.emit_signal("activated")
	level_complete = true

func is_level_complete() -> bool:
	return level_complete

func get_score() -> int:
	return score

func get_lives() -> int:
	return lives

func emit_test_signal(signal_name: String):
	emit_signal("test_signal", signal_name)

func process_physics_step(delta: float):
	# Simulate physics processing for performance testing
	pass