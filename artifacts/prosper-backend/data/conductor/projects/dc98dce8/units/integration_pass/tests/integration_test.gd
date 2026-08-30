extends Node

## Integration test suite for Godot Playtest Runner
## Tests cross-system interactions: level transitions, HUD, collectibles, hazards, exit.

signal test_passed(test_name: String)
signal test_failed(test_name: String, reason: String)
signal integration_complete(report: Dictionary)

@onready var integration_manager = $IntegrationManager
@onready var test_world = $TestWorld
@onready var test_hud = $TestHUD

var test_results: Dictionary = {
	"passed": 0,
	"failed": 0,
	"tests": []
}
var current_test: String = ""

func _ready():
	# Wait for systems to initialize
	yield(get_tree(), "idle_frame")
	run_all_tests()

func run_all_tests():
	test_level_transitions()
	test_hud_updates()
	test_coin_collection()
	test_spike_collisions()
	test_exit_portal()
	test_signal_conflicts()
	test_performance_bottlenecks()
	generate_report()

func test_level_transitions():
	current_test = "Level Transitions"
	var start_level = test_world.get_current_level()
	integration_manager.request_level_change(1)
	yield(integration_manager, "level_changed")
	var new_level = test_world.get_current_level()
	if new_level != 1:
		_test_fail("Level did not change to 1")
		return
	integration_manager.request_level_change(0)
	yield(integration_manager, "level_changed")
	new_level = test_world.get_current_level()
	if new_level != 0:
		_test_fail("Level did not return to 0")
		return
	_test_pass()

func test_hud_updates():
	current_test = "HUD Updates"
	var initial_score = test_hud.get_score()
	integration_manager.simulate_coin_collection(10)
	yield(test_hud, "score_updated")
	var new_score = test_hud.get_score()
	if new_score != initial_score + 10:
		_test_fail("HUD score did not update correctly")
		return
	initial_score = new_score
	integration_manager.simulate_life_loss()
	yield(test_hud, "lives_updated")
	var new_lives = test_hud.get_lives()
	if new_lives != test_hud.get_max_lives() - 1:
		_test_fail("HUD lives did not update correctly")
		return
	_test_pass()

func test_coin_collection():
	current_test = "Coin Collection"
	var initial_score = integration_manager.get_score()
	var coin = test_world.spawn_coin(Vector2(100, 100))
	yield(get_tree(), "idle_frame")
	integration_manager.simulate_player_collect(coin)
	yield(coin, "collected")
	var new_score = integration_manager.get_score()
	if new_score != initial_score + coin.value:
		_test_fail("Coin collection did not update score")
		return
	if coin.is_visible():
		_test_fail("Coin was not removed after collection")
		return
	_test_pass()

func test_spike_collisions():
	current_test = "Spike Collisions"
	var initial_lives = integration_manager.get_lives()
	var spike = test_world.spawn_spike(Vector2(200, 200))
	yield(get_tree(), "idle_frame")
	integration_manager.simulate_player_hit(spike)
	yield(spike, "hit_player")
	var new_lives = integration_manager.get_lives()
	if new_lives >= initial_lives:
		_test_fail("Spike collision did not reduce lives")
		return
	_test_pass()

func test_exit_portal():
	current_test = "Exit Portal"
	var portal = test_world.spawn_exit_portal(Vector2(300, 300))
	yield(get_tree(), "idle_frame")
	integration_manager.simulate_player_enter(portal)
	yield(portal, "activated")
	if not integration_manager.is_level_complete():
		_test_fail("Exit portal did not mark level as complete")
		return
	_test_pass()

func test_signal_conflicts():
	current_test = "Signal Conflicts"
	var conflict_detected = false
	var signal_handler = Node.new()
	signal_handler.connect("tree_entered", Callable(self, "_on_signal_conflict"))
	# Simulate rapid signal emission
	for i in range(100):
		integration_manager.emit_test_signal("test_signal_" + str(i))
	yield(get_tree(), "idle_frame")
	if conflict_detected:
		_test_fail("Signal conflicts detected")
		return
	_test_pass()

func _on_signal_conflict():
	test_results["failed"] += 1
	test_results["tests"].append({
		"name": current_test,
		"status": "failed",
		"reason": "Signal conflict detected"
	})
	emit_signal("test_failed", current_test, "Signal conflict detected")

func test_performance_bottlenecks():
	current_test = "Performance Bottlenecks"
	var start_time = Time.get_ticks_msec()
	for i in range(1000):
		integration_manager.process_physics_step(0.016)
	var end_time = Time.get_ticks_msec()
	var duration = end_time - start_time
	if duration > 50: # 50ms threshold for 1000 steps
		_test_fail("Performance bottleneck detected: " + str(duration) + "ms")
		return
	_test_pass()

func _test_pass():
	test_results["passed"] += 1
	test_results["tests"].append({
		"name": current_test,
		"status": "passed"
	})
	emit_signal("test_passed", current_test)

func _test_fail(reason: String):
	test_results["failed"] += 1
	test_results["tests"].append({
		"name": current_test,
		"status": "failed",
		"reason": reason
	})
	emit_signal("test_failed", current_test, reason)

func generate_report():
	var report = {
		"timestamp": Time.get_unix_time_from_system(),
		"duration_seconds": Time.get_ticks_msec() / 1000.0,
		"summary": {
			"total": test_results["passed"] + test_results["failed"],
			"passed": test_results["passed"],
			"failed": test_results["failed"]
		},
		"tests": test_results["tests"]
	}
	# Save to file
	var file = FileAccess.open("user://integration_report.json", FileAccess.WRITE)
	if file:
		file.store_string(JSON.stringify(report))
		file.close()
	emit_signal("integration_complete", report)