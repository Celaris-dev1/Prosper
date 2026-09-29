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
	var _c_entity_system := Node2D.new()
	_c_entity_system.name = 'entity_system'
	var _n_entity_system_bat_ai_0 = _load_child('res://scripts/entity_system/bat_ai.gd', 'bat_ai')
	if _n_entity_system_bat_ai_0:
		_c_entity_system.add_child(_n_entity_system_bat_ai_0)
	var _n_entity_system_entity_manager_1 = _load_child('res://scripts/entity_system/entity_manager.gd', 'entity_manager')
	if _n_entity_system_entity_manager_1:
		_c_entity_system.add_child(_n_entity_system_entity_manager_1)
	var _n_entity_system_gem_2 = _load_child('res://scripts/entity_system/gem.gd', 'gem')
	if _n_entity_system_gem_2:
		_c_entity_system.add_child(_n_entity_system_gem_2)
	var _n_entity_system_spike_pit_3 = _load_child('res://scripts/entity_system/spike_pit.gd', 'spike_pit')
	if _n_entity_system_spike_pit_3:
		_c_entity_system.add_child(_n_entity_system_spike_pit_3)
	add_child(_c_entity_system)

	var _c_game_manager := Node2D.new()
	_c_game_manager.name = 'game_manager'
	var _n_game_manager_event_bus_0 = _load_child('res://scripts/game_manager/event_bus.gd', 'event_bus')
	if _n_game_manager_event_bus_0:
		_c_game_manager.add_child(_n_game_manager_event_bus_0)
	var _n_game_manager_game_manager_1 = _load_child('res://scripts/game_manager/game_manager.gd', 'game_manager')
	if _n_game_manager_game_manager_1:
		_c_game_manager.add_child(_n_game_manager_game_manager_1)
	add_child(_c_game_manager)

	var _c_level_system := Node2D.new()
	_c_level_system.name = 'level_system'
	var _n_level_system_level_manager_0 = _load_child('res://scripts/level_system/level_manager.gd', 'level_manager')
	if _n_level_system_level_manager_0:
		_c_level_system.add_child(_n_level_system_level_manager_0)
	add_child(_c_level_system)

	var _c_player_controller := Node2D.new()
	_c_player_controller.name = 'player_controller'
	var _n_player_controller_player_0 = _load_child('res://scripts/player_controller/player.gd', 'player')
	if _n_player_controller_player_0:
		var _lc1 := Area2D.new()
		_lc1.name = 'SpikeDetector'
		if not _n_player_controller_player_0.has_node('SpikeDetector'):
			_n_player_controller_player_0.add_child(_lc1)
		_c_player_controller.add_child(_n_player_controller_player_0)
	add_child(_c_player_controller)

	var _c_ui_system := Node2D.new()
	_c_ui_system.name = 'ui_system'
	var _n_ui_system_hud_controller_0 = _load_child('res://scripts/ui_system/hud_controller.gd', 'hud_controller')
	if _n_ui_system_hud_controller_0:
		_c_ui_system.add_child(_n_ui_system_hud_controller_0)
	var _n_ui_system_victory_screen_1 = _load_child('res://scripts/ui_system/victory_screen.gd', 'victory_screen')
	if _n_ui_system_victory_screen_1:
		_c_ui_system.add_child(_n_ui_system_victory_screen_1)
	add_child(_c_ui_system)

