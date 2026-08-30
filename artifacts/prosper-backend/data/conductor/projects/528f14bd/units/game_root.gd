extends Node2D
class_name GameRoot

# Deterministically assembled by core/godot_wirer (Prosper).
# Instantiates every emitted node-based gameplay script into a
# per-unit container; data scripts (RefCounted) are skipped.

func _ready() -> void:
	_wire_units()

# Load a script, instantiate it, and name the instance. Returns
# null if the script is missing or does not produce a Node.
func _load_child(res_path: String, node_name: String) -> Node:
	var s: GDScript = load(res_path)
	if not s:
		return null
	var inst = s.new()
	if not is_instance_of(inst, Node):
		return null
	inst.name = node_name
	return inst

func _wire_units() -> void:
	var _c_brick_level := Node2D.new()
	_c_brick_level.name = 'brick_level'
	var _n_brick_level_brick_0 = _load_child('res://scripts/brick_level/brick.gd', 'brick')
	if _n_brick_level_brick_0:
		_c_brick_level.add_child(_n_brick_level_brick_0)
	add_child(_c_brick_level)

	var _c_integration_pass := Node2D.new()
	_c_integration_pass.name = 'integration_pass'
	var _n_integration_pass_debug_tools_0 = _load_child('res://scripts/integration_pass/debug_tools.gd', 'debug_tools')
	if _n_integration_pass_debug_tools_0:
		_c_integration_pass.add_child(_n_integration_pass_debug_tools_0)
	var _n_integration_pass_integration_manager_1 = _load_child('res://scripts/integration_pass/integration_manager.gd', 'integration_manager')
	if _n_integration_pass_integration_manager_1:
		var _lc2 := Node.new()
		_lc2.name = 'DebugTools'
		if not _n_integration_pass_integration_manager_1.has_node('DebugTools'):
			_n_integration_pass_integration_manager_1.add_child(_lc2)
		_c_integration_pass.add_child(_n_integration_pass_integration_manager_1)
	add_child(_c_integration_pass)

	var _c_paddle_collision := Node2D.new()
	_c_paddle_collision.name = 'paddle_collision'
	var _n_paddle_collision_ball_0 = _load_child('res://scripts/paddle_collision/ball.gd', 'ball')
	if _n_paddle_collision_ball_0:
		_c_paddle_collision.add_child(_n_paddle_collision_ball_0)
	var _n_paddle_collision_paddle_1 = _load_child('res://scripts/paddle_collision/paddle.gd', 'paddle')
	if _n_paddle_collision_paddle_1:
		_c_paddle_collision.add_child(_n_paddle_collision_paddle_1)
	add_child(_c_paddle_collision)

	var _c_score_system := Node2D.new()
	_c_score_system.name = 'score_system'
	var _n_score_system_lives_manager_0 = _load_child('res://scripts/score_system/lives_manager.gd', 'lives_manager')
	if _n_score_system_lives_manager_0:
		var _lc1 := Label.new()
		_lc1.name = 'LivesDisplay'
		if not _n_score_system_lives_manager_0.has_node('LivesDisplay'):
			_n_score_system_lives_manager_0.add_child(_lc1)
		_c_score_system.add_child(_n_score_system_lives_manager_0)
	var _n_score_system_score_display_2 = _load_child('res://scripts/score_system/score_display.gd', 'score_display')
	if _n_score_system_score_display_2:
		_c_score_system.add_child(_n_score_system_score_display_2)
	var _n_score_system_score_manager_3 = _load_child('res://scripts/score_system/score_manager.gd', 'score_manager')
	if _n_score_system_score_manager_3:
		var _lc4 := Node.new()
		_lc4.name = 'ScoreLabel'
		if not _n_score_system_score_manager_3.has_node('ScoreLabel'):
			_n_score_system_score_manager_3.add_child(_lc4)
		var _lc5 := Node.new()
		_lc5.name = 'LivesLabel'
		if not _n_score_system_score_manager_3.has_node('LivesLabel'):
			_n_score_system_score_manager_3.add_child(_lc5)
		_c_score_system.add_child(_n_score_system_score_manager_3)
	add_child(_c_score_system)

