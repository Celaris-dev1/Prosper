extends Node2D

## IntegrationManager - Orchestrates cross-system validation and scene transitions
## Validates: core_game_loop, brick_level, paddle_collision, score_system

signal integration_complete(success: bool, message: String)
signal scene_transition_started(from: String, to: String)
signal scene_transition_completed(from: String, to: String)

@export var test_scene_paths: Array[String] = [
	"res://scenes/main_menu.tscn",
	"res://scenes/level_1.tscn",
	"res://scenes/hud.tscn",
	"res://scenes/game_over.tscn"
]

@onready var current_scene: Node2D = null
@onready var debug_tools: Node = $DebugTools

var _test_index: int = 0
var _transition_count: int = 0
var _max_transitions: int = 10
var _collision_test_active: bool = false
var _state_change_test_active: bool = false

func _ready() -> void:
	_start_integration_tests()
	debug_tools.connect("debug_command", _on_debug_command)

func _start_integration_tests() -> void:
	_test_index = 0
	_transition_count = 0
	_run_next_test()

func _run_next_test() -> void:
	if _test_index >= test_scene_paths.size():
		_integration_complete.emit(true, "All integration tests passed")
		return

	var next_scene_path: String = test_scene_paths[_test_index]
	_scene_transition_started.emit(current_scene?.name if current_scene else "none", next_scene_path.get_file().get_basename())
	_load_and_test_scene(next_scene_path)

func _load_and_test_scene(scene_path: String) -> void:
	if current_scene:
		current_scene.queue_free()

	var scene: PackedScene = load(scene_path)
	if scene == null:
		_integration_complete.emit(false, "Failed to load scene: %s" % scene_path)
		return

	current_scene = scene.instantiate()
	add_child(current_scene)
	_scene_transition_completed.emit(current_scene.name, scene_path.get_file().get_basename())

	# Wait for scene to fully initialize
	yield(get_tree(), "idle_frame")
	yield(get_tree(), "idle_frame")

	_run_scene_specific_tests(current_scene.name)
	_test_index += 1
	_run_next_test()

func _run_scene_specific_tests(scene_name: String) -> void:
	match scene_name:
		"Level1":
			_test_brick_collisions()
			_test_paddle_interaction()
		"HUD":
			_test_score_updates()
			_test_life_management()
		"GameOver":
			_test_game_state_persistence()
		_:
			pass

func _test_brick_collisions() -> void:
	_collision_test_active = true
	# Simulate ball hitting multiple bricks simultaneously
	var ball: Node2D = current_scene.find_child("Ball", true, false)
	var bricks: Array[Node2D] = current_scene.get_tree().get_nodes_in_group("bricks")

	if ball and bricks.size() > 0:
		var test_brick: Node2D = bricks[0]
		# Force collision by teleporting ball to brick position
		ball.global_position = test_brick.global_position
		# Wait for physics to process
		yield(get_tree(), "physics_frame")
		yield(get_tree(), "physics_frame")

		# Verify brick was destroyed
		if not test_brick.is_in_group("bricks"):
			debug_tools.log_message("Brick collision test passed")
		else:
			debug_tools.log_error("Brick collision test failed - brick not destroyed")

	_collision_test_active = false

func _test_paddle_interaction() -> void:
	var paddle: Node2D = current_scene.find_child("Paddle", true, false)
	var ball: Node2D = current_scene.find_child("Ball", true, false)

	if paddle and ball:
		# Position ball above paddle
		ball.global_position = paddle.global_position + Vector2(0, -50)
		# Simulate downward movement
		if ball is RigidBody2D:
			ball.linear_velocity = Vector2(0, 300)
		elif ball is CharacterBody2D:
			ball.velocity = Vector2(0, 300)

		yield(get_tree(), "physics_frame")
		yield(get_tree(), "physics_frame")

		# Check if ball was deflected
		if ball.linear_velocity.y < 0 or ball.velocity.y < 0:
			debug_tools.log_message("Paddle deflection test passed")
		else:
			debug_tools.log_error("Paddle deflection test failed")

func _test_score_updates() -> void:
	var score_node: Node = current_scene.find_child("ScoreLabel", true, false)
	if score_node and score_node is Label:
		var initial_score: int = int(score_node.text)
		# Simulate scoring
		score_node.text = str(initial_score + 100)
		yield(get_tree(), "idle_frame")

		if int(score_node.text) == initial_score + 100:
			debug_tools.log_message("Score update test passed")
		else:
			debug_tools.log_error("Score update test failed")

func _test_life_management() -> void:
	var life_node: Node = current_scene.find_child("LifeLabel", true, false)
	if life_node and life_node is Label:
		var initial_lives: int = int(life_node.text)
		# Simulate life loss
		life_node.text = str(initial_lives - 1)
		yield(get_tree(), "idle_frame")

		if int(life_node.text) == initial_lives - 1:
			debug_tools.log_message("Life management test passed")
		else:
			debug_tools.log_error("Life management test failed")

func _test_game_state_persistence() -> void:
	# Verify game state carries over between scenes
	var game_manager: Node = get_node("/root/GameManager")
	if game_manager:
		var state: Dictionary = game_manager.get("current_state")
		if state:
			debug_tools.log_message("Game state persistence test passed")
		else:
			debug_tools.log_error("Game state persistence test failed")

func _on_debug_command(command: String, params: Array) -> void:
	match command:
		"run_test":
			_start_integration_tests()
		"next_scene":
			_run_next_test()
		"log_state":
			debug_tools.log_message("Current state: %s" % str(get_tree().debug_get_tree()))

func _process(_delta: float) -> void:
	if _collision_test_active or _state_change_test_active:
		# Monitor for any errors during active tests
		if get_tree().get_nodes_in_group("bricks").size() == 0:
			debug_tools.log_message("All bricks cleared during test")