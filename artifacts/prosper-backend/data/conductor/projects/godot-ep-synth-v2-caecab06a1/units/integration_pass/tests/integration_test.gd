extends "res://test_frame.gd"

# Integration test suite for Godot Ep Synth V2
# Tests scene transitions, win/lose states, HUD updates, and cross-system signals

func _ready():
	# Run all integration tests
	_test_scene_references()
	_test_win_lose_states()
	_test_hud_updates()
	_test_signal_conflicts()
	_test_performance_bottlenecks()
	_test_missing_dependencies()
	# Emit test completion signal
	TestFrame.end_test("integration_pass")

func _test_scene_references():
	var main_menu = preload("res://scenes/main_menu.tscn")
	var game_over = preload("res://scenes/game_over.tscn")
	var victory = preload("res://scenes/victory.tscn")

	assert(main_menu != null, "Main menu scene missing")
	assert(game_over != null, "Game over scene missing")
	assert(victory != null, "Victory scene missing")

	# Test scene instantiation
	var main_menu_inst = main_menu.instantiate()
	var game_over_inst = game_over.instantiate()
	var victory_inst = victory.instantiate()

	assert(main_menu_inst is Node, "Main menu instantiation failed")
	assert(game_over_inst is Node, "Game over instantiation failed")
	assert(victory_inst is Node, "Victory instantiation failed")

	# Cleanup
	main_menu_inst.queue_free()
	game_over_inst.queue_free()
	victory_inst.queue_free()

func _test_win_lose_states():
	var main = preload("res://scripts/main.gd")
	var main_node = Node.new()
	main_node.set_script(main)

	# Test initial state
	assert(main_node.get("game_state") == "menu", "Initial state should be menu")

	# Simulate game start
	main_node.call("_on_game_start")
	assert(main_node.get("game_state") == "playing", "State should transition to playing")

	# Simulate victory
	main_node.call("_on_victory")
	assert(main_node.get("game_state") == "victory", "State should transition to victory")

	# Simulate game over
	main_node.call("_on_game_over")
	assert(main_node.get("game_state") == "game_over", "State should transition to game_over")

func _test_hud_updates():
	var main = preload("res://scripts/main.gd")
	var main_node = Node.new()
	main_node.set_script(main)

	# Mock HUD node
	var hud = Node.new()
	hud.set_name("HUD")
	main_node.add_child(hud)
	hud.set_meta("score", 0)
	hud.set_meta("health", 100)

	# Test score update
	main_node.call("_update_hud", {"score": 100, "health": 80})
	assert(hud.get_meta("score") == 100, "HUD score should update")
	assert(hud.get_meta("health") == 80, "HUD health should update")

func _test_signal_conflicts():
	# Test that signals don't conflict between systems
	var player_controller = preload("res://player_controller.gd")
	var enemy_system = preload("res://enemy_system.gd")

	var player = Node.new()
	player.set_script(player_controller)

	var enemy = Node.new()
	enemy.set_script(enemy_system)

	# Both should have unique signal names
	var player_signals = player.get_signal_list()
	var enemy_signals = enemy.get_signal_list()

	for signal in player_signals:
		assert(not signal.name in [es.name for es in enemy_signals], \
			"Signal conflict detected: " + signal.name)

func _test_performance_bottlenecks():
	# Test that wave spawning doesn't cause performance issues
	var wave_manager = preload("res://wave_manager.gd")
	var wave_node = Node.new()
	wave_node.set_script(wave_manager)

	# Simulate 100 waves (should complete in reasonable time)
	var start_time = Time.get_ticks_msec()
	for i in range(100):
		wave_node.call("_spawn_wave", i)
	var end_time = Time.get_ticks_msec()

	assert((end_time - start_time) < 1000, "Wave spawning performance test failed")

func _test_missing_dependencies():
	# Test error handling for missing dependencies
	var main = preload("res://scripts/main.gd")
	var main_node = Node.new()
	main_node.set_script(main)

	# Remove a required dependency
	var original_hud = main_node.get_node_or_null("HUD")
	if original_hud:
		original_hud.queue_free()

	# Should handle missing HUD gracefully
	main_node.call("_update_hud", {"score": 50})
	# If we get here without crash, test passes