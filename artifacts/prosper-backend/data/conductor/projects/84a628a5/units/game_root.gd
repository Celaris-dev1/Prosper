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
	var _c_core_gameplay := Node2D.new()
	_c_core_gameplay.name = 'core_gameplay'
	var _n_core_gameplay_game_manager_0 = _load_child('res://scripts/core_gameplay/game_manager.gd', 'game_manager')
	if _n_core_gameplay_game_manager_0:
		_c_core_gameplay.add_child(_n_core_gameplay_game_manager_0)
	add_child(_c_core_gameplay)

	var _c_integration_pass := Node2D.new()
	_c_integration_pass.name = 'integration_pass'
	var _n_integration_pass_game_manager_0 = _load_child('res://scripts/integration_pass/game_manager.gd', 'game_manager')
	if _n_integration_pass_game_manager_0:
		_c_integration_pass.add_child(_n_integration_pass_game_manager_0)
	var _n_integration_pass_main_1 = _load_child('res://scripts/integration_pass/main.gd', 'main')
	if _n_integration_pass_main_1:
		_c_integration_pass.add_child(_n_integration_pass_main_1)
	add_child(_c_integration_pass)

	var _c_ui_system := Node2D.new()
	_c_ui_system.name = 'ui_system'
	var _n_ui_system_game_over_0 = _load_child('res://scripts/ui_system/game_over.gd', 'game_over')
	if _n_ui_system_game_over_0:
		var _lc1 := Label.new()
		_lc1.name = 'FinalScoreLabel'
		if not _n_ui_system_game_over_0.has_node('FinalScoreLabel'):
			_n_ui_system_game_over_0.add_child(_lc1)
		var _lc2 := Node.new()
		_lc2.name = 'RestartButton'
		if not _n_ui_system_game_over_0.has_node('RestartButton'):
			_n_ui_system_game_over_0.add_child(_lc2)
		var _lc3 := Node.new()
		_lc3.name = 'MainMenuButton'
		if not _n_ui_system_game_over_0.has_node('MainMenuButton'):
			_n_ui_system_game_over_0.add_child(_lc3)
		_c_ui_system.add_child(_n_ui_system_game_over_0)
	var _n_ui_system_hud_4 = _load_child('res://scripts/ui_system/hud.gd', 'hud')
	if _n_ui_system_hud_4:
		var _lc5 := Label.new()
		_lc5.name = 'ScoreLabel'
		if not _n_ui_system_hud_4.has_node('ScoreLabel'):
			_n_ui_system_hud_4.add_child(_lc5)
		var _lc6 := Node.new()
		_lc6.name = 'PauseButton'
		if not _n_ui_system_hud_4.has_node('PauseButton'):
			_n_ui_system_hud_4.add_child(_lc6)
		_c_ui_system.add_child(_n_ui_system_hud_4)
	var _n_ui_system_main_menu_7 = _load_child('res://scripts/ui_system/main_menu.gd', 'main_menu')
	if _n_ui_system_main_menu_7:
		var _lc8 := Node.new()
		_lc8.name = 'StartButton'
		if not _n_ui_system_main_menu_7.has_node('StartButton'):
			_n_ui_system_main_menu_7.add_child(_lc8)
		_c_ui_system.add_child(_n_ui_system_main_menu_7)
	var _n_ui_system_ui_manager_9 = _load_child('res://scripts/ui_system/ui_manager.gd', 'ui_manager')
	if _n_ui_system_ui_manager_9:
		_c_ui_system.add_child(_n_ui_system_ui_manager_9)
	var _n_ui_system_game_over_10 = _load_child('res://scripts/ui_system/game_over.gd', 'game_over')
	if _n_ui_system_game_over_10:
		var _lc11 := Label.new()
		_lc11.name = 'FinalScoreLabel'
		if not _n_ui_system_game_over_10.has_node('FinalScoreLabel'):
			_n_ui_system_game_over_10.add_child(_lc11)
		var _lc12 := Node.new()
		_lc12.name = 'RestartButton'
		if not _n_ui_system_game_over_10.has_node('RestartButton'):
			_n_ui_system_game_over_10.add_child(_lc12)
		_c_ui_system.add_child(_n_ui_system_game_over_10)
	var _n_ui_system_hud_13 = _load_child('res://scripts/ui_system/hud.gd', 'hud')
	if _n_ui_system_hud_13:
		var _lc14 := Label.new()
		_lc14.name = 'ScoreLabel'
		if not _n_ui_system_hud_13.has_node('ScoreLabel'):
			_n_ui_system_hud_13.add_child(_lc14)
		_c_ui_system.add_child(_n_ui_system_hud_13)
	var _n_ui_system_main_menu_15 = _load_child('res://scripts/ui_system/main_menu.gd', 'main_menu')
	if _n_ui_system_main_menu_15:
		var _lc16 := Node.new()
		_lc16.name = 'StartButton'
		if not _n_ui_system_main_menu_15.has_node('StartButton'):
			_n_ui_system_main_menu_15.add_child(_lc16)
		_c_ui_system.add_child(_n_ui_system_main_menu_15)
	var _n_ui_system_ui_manager_17 = _load_child('res://scripts/ui_system/ui_manager.gd', 'ui_manager')
	if _n_ui_system_ui_manager_17:
		_c_ui_system.add_child(_n_ui_system_ui_manager_17)
	add_child(_c_ui_system)

