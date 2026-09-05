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
	var _n_integration_pass_main_0 = _load_child('res://scripts/integration_pass/main.gd', 'main')
	if _n_integration_pass_main_0:
		_c_integration_pass.add_child(_n_integration_pass_main_0)
	add_child(_c_integration_pass)

	var _c_scripts := Node2D.new()
	_c_scripts.name = 'scripts'
	var _n_scripts_game_manager_0 = _load_child('res://scripts/scripts/game_manager.gd', 'game_manager')
	if _n_scripts_game_manager_0:
		_c_scripts.add_child(_n_scripts_game_manager_0)
	var _n_scripts_game_over_1 = _load_child('res://scripts/scripts/game_over.gd', 'game_over')
	if _n_scripts_game_over_1:
		_c_scripts.add_child(_n_scripts_game_over_1)
	var _n_scripts_global_2 = _load_child('res://scripts/scripts/global.gd', 'global')
	if _n_scripts_global_2:
		_c_scripts.add_child(_n_scripts_global_2)
	var _n_scripts_hud_3 = _load_child('res://scripts/scripts/hud.gd', 'hud')
	if _n_scripts_hud_3:
		_c_scripts.add_child(_n_scripts_hud_3)
	var _n_scripts_main_4 = _load_child('res://scripts/scripts/main.gd', 'main')
	if _n_scripts_main_4:
		_c_scripts.add_child(_n_scripts_main_4)
	var _n_scripts_main_menu_5 = _load_child('res://scripts/scripts/main_menu.gd', 'main_menu')
	if _n_scripts_main_menu_5:
		_c_scripts.add_child(_n_scripts_main_menu_5)
	var _n_scripts_ui_manager_6 = _load_child('res://scripts/scripts/ui_manager.gd', 'ui_manager')
	if _n_scripts_ui_manager_6:
		var _lc7 := Control.new()
		_lc7.name = 'MainMenu'
		if not _n_scripts_ui_manager_6.has_node('MainMenu'):
			_n_scripts_ui_manager_6.add_child(_lc7)
		var _lc8 := CanvasLayer.new()
		_lc8.name = 'HUD'
		if not _n_scripts_ui_manager_6.has_node('HUD'):
			_n_scripts_ui_manager_6.add_child(_lc8)
		var _lc9 := Control.new()
		_lc9.name = 'GameOver'
		if not _n_scripts_ui_manager_6.has_node('GameOver'):
			_n_scripts_ui_manager_6.add_child(_lc9)
		_c_scripts.add_child(_n_scripts_ui_manager_6)
	add_child(_c_scripts)

	var _c_ui_system := Node2D.new()
	_c_ui_system.name = 'ui_system'
	var _n_ui_system_game_world_0 = _load_child('res://scripts/ui_system/game_world.gd', 'game_world')
	if _n_ui_system_game_world_0:
		_c_ui_system.add_child(_n_ui_system_game_world_0)
	add_child(_c_ui_system)

