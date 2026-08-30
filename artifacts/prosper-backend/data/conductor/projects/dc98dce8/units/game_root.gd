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
	if not s.can_instantiate():
		push_warning('Cannot instantiate: ' + res_path)
		return null
	var inst = s.new()
	if not is_instance_of(inst, Node):
		return null
	inst.name = node_name
	return inst

func _wire_units() -> void:
	var _c_collectible_system := Node2D.new()
	_c_collectible_system.name = 'collectible_system'
	var _n_collectible_system_coin_0 = _load_child('res://scripts/collectible_system/coin.gd', 'coin')
	if _n_collectible_system_coin_0:
		_c_collectible_system.add_child(_n_collectible_system_coin_0)
	var _n_collectible_system_score_manager_1 = _load_child('res://scripts/collectible_system/score_manager.gd', 'score_manager')
	if _n_collectible_system_score_manager_1:
		_c_collectible_system.add_child(_n_collectible_system_score_manager_1)
	add_child(_c_collectible_system)

	var _c_hud_system := Node2D.new()
	_c_hud_system.name = 'hud_system'
	var _n_hud_system_hud_controller_0 = _load_child('res://scripts/hud_system/hud_controller.gd', 'hud_controller')
	if _n_hud_system_hud_controller_0:
		var _lc1 := Label.new()
		_lc1.name = 'ScoreLabel'
		if not _n_hud_system_hud_controller_0.has_node('ScoreLabel'):
			_n_hud_system_hud_controller_0.add_child(_lc1)
		var _lc2 := Label.new()
		_lc2.name = 'LivesLabel'
		if not _n_hud_system_hud_controller_0.has_node('LivesLabel'):
			_n_hud_system_hud_controller_0.add_child(_lc2)
		var _lc3 := Label.new()
		_lc3.name = 'LevelLabel'
		if not _n_hud_system_hud_controller_0.has_node('LevelLabel'):
			_n_hud_system_hud_controller_0.add_child(_lc3)
		_c_hud_system.add_child(_n_hud_system_hud_controller_0)
	var _n_hud_system_score_display_4 = _load_child('res://scripts/hud_system/score_display.gd', 'score_display')
	if _n_hud_system_score_display_4:
		_c_hud_system.add_child(_n_hud_system_score_display_4)
	add_child(_c_hud_system)

	var _c_integration_pass := Node2D.new()
	_c_integration_pass.name = 'integration_pass'
	var _n_integration_pass_integration_manager_0 = _load_child('res://scripts/integration_pass/integration_manager.gd', 'integration_manager')
	if _n_integration_pass_integration_manager_0:
		_c_integration_pass.add_child(_n_integration_pass_integration_manager_0)
	add_child(_c_integration_pass)

	var _c_level_system := Node2D.new()
	_c_level_system.name = 'level_system'
	var _n_level_system_level_loader_0 = _load_child('res://scripts/level_system/level_loader.gd', 'level_loader')
	if _n_level_system_level_loader_0:
		var _lc1 := Node.new()
		_lc1.name = 'LevelManager'
		if not _n_level_system_level_loader_0.has_node('LevelManager'):
			_n_level_system_level_loader_0.add_child(_lc1)
		_c_level_system.add_child(_n_level_system_level_loader_0)
	var _n_level_system_level_manager_2 = _load_child('res://scripts/level_system/level_manager.gd', 'level_manager')
	if _n_level_system_level_manager_2:
		var _lc3 := Area2D.new()
		_lc3.name = 'Portal'
		if not _n_level_system_level_manager_2.has_node('Portal'):
			_n_level_system_level_manager_2.add_child(_lc3)
		var _lc4 := Node.new()
		_lc4.name = 'Portal/AnimationPlayer'
		if not _n_level_system_level_manager_2.has_node('Portal/AnimationPlayer'):
			_n_level_system_level_manager_2.add_child(_lc4)
		_c_level_system.add_child(_n_level_system_level_manager_2)
	add_child(_c_level_system)

	var _c_player_controller := Node2D.new()
	_c_player_controller.name = 'player_controller'
	var _n_player_controller_player_animations_0 = _load_child('res://scripts/player_controller/player_animations.gd', 'player_animations')
	if _n_player_controller_player_animations_0:
		var _lc1 := Node.new()
		_lc1.name = 'AnimationPlayer'
		if not _n_player_controller_player_animations_0.has_node('AnimationPlayer'):
			_n_player_controller_player_animations_0.add_child(_lc1)
		var _lc2 := Sprite2D.new()
		_lc2.name = 'Sprite2D'
		if not _n_player_controller_player_animations_0.has_node('Sprite2D'):
			_n_player_controller_player_animations_0.add_child(_lc2)
		_c_player_controller.add_child(_n_player_controller_player_animations_0)
	var _n_player_controller_player_controller_3 = _load_child('res://scripts/player_controller/player_controller.gd', 'player_controller')
	if _n_player_controller_player_controller_3:
		var _lc4 := Node.new()
		_lc4.name = 'AnimationPlayer'
		if not _n_player_controller_player_controller_3.has_node('AnimationPlayer'):
			_n_player_controller_player_controller_3.add_child(_lc4)
		var _lc5 := Sprite2D.new()
		_lc5.name = 'Sprite2D'
		if not _n_player_controller_player_controller_3.has_node('Sprite2D'):
			_n_player_controller_player_controller_3.add_child(_lc5)
		var _lc6 := Node.new()
		_lc6.name = 'CollisionShape2D'
		if not _n_player_controller_player_controller_3.has_node('CollisionShape2D'):
			_n_player_controller_player_controller_3.add_child(_lc6)
		_c_player_controller.add_child(_n_player_controller_player_controller_3)
	add_child(_c_player_controller)

