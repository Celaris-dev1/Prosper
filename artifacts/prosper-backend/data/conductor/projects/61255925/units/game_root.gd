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
		var _lc1 := Node.new()
		_lc1.name = 'Sprite2D'
		if not _n_collectible_system_coin_0.has_node('Sprite2D'):
			_n_collectible_system_coin_0.add_child(_lc1)
		var _lc2 := Node.new()
		_lc2.name = 'CollisionShape2D'
		if not _n_collectible_system_coin_0.has_node('CollisionShape2D'):
			_n_collectible_system_coin_0.add_child(_lc2)
		_c_collectible_system.add_child(_n_collectible_system_coin_0)
	var _n_collectible_system_collectible_manager_3 = _load_child('res://scripts/collectible_system/collectible_manager.gd', 'collectible_manager')
	if _n_collectible_system_collectible_manager_3:
		_c_collectible_system.add_child(_n_collectible_system_collectible_manager_3)
	add_child(_c_collectible_system)

	var _c_hazard_system := Node2D.new()
	_c_hazard_system.name = 'hazard_system'
	var _n_hazard_system_hazard_manager_0 = _load_child('res://scripts/hazard_system/hazard_manager.gd', 'hazard_manager')
	if _n_hazard_system_hazard_manager_0:
		_c_hazard_system.add_child(_n_hazard_system_hazard_manager_0)
	var _n_hazard_system_spike_1 = _load_child('res://scripts/hazard_system/spike.gd', 'spike')
	if _n_hazard_system_spike_1:
		_c_hazard_system.add_child(_n_hazard_system_spike_1)
	add_child(_c_hazard_system)

	var _c_level_system := Node2D.new()
	_c_level_system.name = 'level_system'
	var _n_level_system_level_manager_0 = _load_child('res://scripts/level_system/level_manager.gd', 'level_manager')
	if _n_level_system_level_manager_0:
		_c_level_system.add_child(_n_level_system_level_manager_0)
	var _n_level_system_progression_1 = _load_child('res://scripts/level_system/progression.gd', 'progression')
	if _n_level_system_progression_1:
		_c_level_system.add_child(_n_level_system_progression_1)
	add_child(_c_level_system)

