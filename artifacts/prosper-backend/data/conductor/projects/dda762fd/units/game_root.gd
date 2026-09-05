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
	var _n_core_gameplay_game_0 = _load_child('res://scripts/core_gameplay/game.gd', 'game')
	if _n_core_gameplay_game_0:
		var _lc1 := Node.new()
		_lc1.name = 'Player'
		if not _n_core_gameplay_game_0.has_node('Player'):
			_n_core_gameplay_game_0.add_child(_lc1)
		var _lc2 := Node.new()
		_lc2.name = 'ObstacleManager'
		if not _n_core_gameplay_game_0.has_node('ObstacleManager'):
			_n_core_gameplay_game_0.add_child(_lc2)
		var _lc3 := Node.new()
		_lc3.name = 'GameManager'
		if not _n_core_gameplay_game_0.has_node('GameManager'):
			_n_core_gameplay_game_0.add_child(_lc3)
		_c_core_gameplay.add_child(_n_core_gameplay_game_0)
	var _n_core_gameplay_game_manager_4 = _load_child('res://scripts/core_gameplay/game_manager.gd', 'game_manager')
	if _n_core_gameplay_game_manager_4:
		_c_core_gameplay.add_child(_n_core_gameplay_game_manager_4)
	var _n_core_gameplay_obstacle_5 = _load_child('res://scripts/core_gameplay/obstacle.gd', 'obstacle')
	if _n_core_gameplay_obstacle_5:
		var _lc6 := Node.new()
		_lc6.name = 'Area3D'
		if not _n_core_gameplay_obstacle_5.has_node('Area3D'):
			_n_core_gameplay_obstacle_5.add_child(_lc6)
		_c_core_gameplay.add_child(_n_core_gameplay_obstacle_5)
	var _n_core_gameplay_obstacle_manager_7 = _load_child('res://scripts/core_gameplay/obstacle_manager.gd', 'obstacle_manager')
	if _n_core_gameplay_obstacle_manager_7:
		_c_core_gameplay.add_child(_n_core_gameplay_obstacle_manager_7)
	var _n_core_gameplay_orb_8 = _load_child('res://scripts/core_gameplay/orb.gd', 'orb')
	if _n_core_gameplay_orb_8:
		var _lc9 := Node.new()
		_lc9.name = 'Area3D'
		if not _n_core_gameplay_orb_8.has_node('Area3D'):
			_n_core_gameplay_orb_8.add_child(_lc9)
		_c_core_gameplay.add_child(_n_core_gameplay_orb_8)
	add_child(_c_core_gameplay)

	var _c_integration_pass := Node2D.new()
	_c_integration_pass.name = 'integration_pass'
	var _n_integration_pass_obstacle_0 = _load_child('res://scripts/integration_pass/obstacle.gd', 'obstacle')
	if _n_integration_pass_obstacle_0:
		_c_integration_pass.add_child(_n_integration_pass_obstacle_0)
	var _n_integration_pass_obstacle_manager_1 = _load_child('res://scripts/integration_pass/obstacle_manager.gd', 'obstacle_manager')
	if _n_integration_pass_obstacle_manager_1:
		_c_integration_pass.add_child(_n_integration_pass_obstacle_manager_1)
	var _n_integration_pass_orb_2 = _load_child('res://scripts/integration_pass/orb.gd', 'orb')
	if _n_integration_pass_orb_2:
		_c_integration_pass.add_child(_n_integration_pass_orb_2)
	add_child(_c_integration_pass)

	var _c_scripts := Node2D.new()
	_c_scripts.name = 'scripts'
	var _n_scripts_Main_0 = _load_child('res://scripts/scripts/Main.gd', 'Main')
	if _n_scripts_Main_0:
		_c_scripts.add_child(_n_scripts_Main_0)
	var _n_scripts_game_1 = _load_child('res://scripts/scripts/game.gd', 'game')
	if _n_scripts_game_1:
		var _lc2 := Timer.new()
		_lc2.name = 'SpawnTimer'
		if not _n_scripts_game_1.has_node('SpawnTimer'):
			_n_scripts_game_1.add_child(_lc2)
		_c_scripts.add_child(_n_scripts_game_1)
	var _n_scripts_game_manager_3 = _load_child('res://scripts/scripts/game_manager.gd', 'game_manager')
	if _n_scripts_game_manager_3:
		_c_scripts.add_child(_n_scripts_game_manager_3)
	var _n_scripts_game_over_4 = _load_child('res://scripts/scripts/game_over.gd', 'game_over')
	if _n_scripts_game_over_4:
		_c_scripts.add_child(_n_scripts_game_over_4)
	var _n_scripts_hud_5 = _load_child('res://scripts/scripts/hud.gd', 'hud')
	if _n_scripts_hud_5:
		_c_scripts.add_child(_n_scripts_hud_5)
	var _n_scripts_main_6 = _load_child('res://scripts/scripts/main.gd', 'main')
	if _n_scripts_main_6:
		_c_scripts.add_child(_n_scripts_main_6)
	var _n_scripts_main_menu_7 = _load_child('res://scripts/scripts/main_menu.gd', 'main_menu')
	if _n_scripts_main_menu_7:
		_c_scripts.add_child(_n_scripts_main_menu_7)
	var _n_scripts_menu_8 = _load_child('res://scripts/scripts/menu.gd', 'menu')
	if _n_scripts_menu_8:
		var _lc9 := Node.new()
		_lc9.name = 'StartButton'
		if not _n_scripts_menu_8.has_node('StartButton'):
			_n_scripts_menu_8.add_child(_lc9)
		var _lc10 := Node.new()
		_lc10.name = 'QuitButton'
		if not _n_scripts_menu_8.has_node('QuitButton'):
			_n_scripts_menu_8.add_child(_lc10)
		_c_scripts.add_child(_n_scripts_menu_8)
	var _n_scripts_obstacle_manager_11 = _load_child('res://scripts/scripts/obstacle_manager.gd', 'obstacle_manager')
	if _n_scripts_obstacle_manager_11:
		_c_scripts.add_child(_n_scripts_obstacle_manager_11)
	var _n_scripts_ui_manager_12 = _load_child('res://scripts/scripts/ui_manager.gd', 'ui_manager')
	if _n_scripts_ui_manager_12:
		_c_scripts.add_child(_n_scripts_ui_manager_12)
	var _n_scripts_ui_system_13 = _load_child('res://scripts/scripts/ui_system.gd', 'ui_system')
	if _n_scripts_ui_system_13:
		var _lc14 := Control.new()
		_lc14.name = 'MenuScreen'
		if not _n_scripts_ui_system_13.has_node('MenuScreen'):
			_n_scripts_ui_system_13.add_child(_lc14)
		var _lc15 := Control.new()
		_lc15.name = 'HudScreen'
		if not _n_scripts_ui_system_13.has_node('HudScreen'):
			_n_scripts_ui_system_13.add_child(_lc15)
		var _lc16 := Control.new()
		_lc16.name = 'GameOverScreen'
		if not _n_scripts_ui_system_13.has_node('GameOverScreen'):
			_n_scripts_ui_system_13.add_child(_lc16)
		_c_scripts.add_child(_n_scripts_ui_system_13)
	add_child(_c_scripts)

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
		_c_ui_system.add_child(_n_ui_system_game_over_0)
	var _n_ui_system_hud_3 = _load_child('res://scripts/ui_system/hud.gd', 'hud')
	if _n_ui_system_hud_3:
		var _lc4 := Label.new()
		_lc4.name = 'ScoreLabel'
		if not _n_ui_system_hud_3.has_node('ScoreLabel'):
			_n_ui_system_hud_3.add_child(_lc4)
		var _lc5 := Label.new()
		_lc5.name = 'LivesLabel'
		if not _n_ui_system_hud_3.has_node('LivesLabel'):
			_n_ui_system_hud_3.add_child(_lc5)
		_c_ui_system.add_child(_n_ui_system_hud_3)
	var _n_ui_system_main_menu_6 = _load_child('res://scripts/ui_system/main_menu.gd', 'main_menu')
	if _n_ui_system_main_menu_6:
		var _lc7 := Node.new()
		_lc7.name = 'StartButton'
		if not _n_ui_system_main_menu_6.has_node('StartButton'):
			_n_ui_system_main_menu_6.add_child(_lc7)
		_c_ui_system.add_child(_n_ui_system_main_menu_6)
	var _n_ui_system_ui_manager_8 = _load_child('res://scripts/ui_system/ui_manager.gd', 'ui_manager')
	if _n_ui_system_ui_manager_8:
		var _lc9 := CanvasLayer.new()
		_lc9.name = 'HUD'
		if not _n_ui_system_ui_manager_8.has_node('HUD'):
			_n_ui_system_ui_manager_8.add_child(_lc9)
		var _lc10 := Control.new()
		_lc10.name = 'MainMenu'
		if not _n_ui_system_ui_manager_8.has_node('MainMenu'):
			_n_ui_system_ui_manager_8.add_child(_lc10)
		var _lc11 := Control.new()
		_lc11.name = 'GameOver'
		if not _n_ui_system_ui_manager_8.has_node('GameOver'):
			_n_ui_system_ui_manager_8.add_child(_lc11)
		_c_ui_system.add_child(_n_ui_system_ui_manager_8)
	add_child(_c_ui_system)

