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
	var _c_integration_pass := Node2D.new()
	_c_integration_pass.name = 'integration_pass'
	var _n_integration_pass_core_gameplay_0 = _load_child('res://scripts/integration_pass/core_gameplay.gd', 'core_gameplay')
	if _n_integration_pass_core_gameplay_0:
		_c_integration_pass.add_child(_n_integration_pass_core_gameplay_0)
	var _n_integration_pass_game_manager_1 = _load_child('res://scripts/integration_pass/game_manager.gd', 'game_manager')
	if _n_integration_pass_game_manager_1:
		_c_integration_pass.add_child(_n_integration_pass_game_manager_1)
	var _n_integration_pass_ui_system_2 = _load_child('res://scripts/integration_pass/ui_system.gd', 'ui_system')
	if _n_integration_pass_ui_system_2:
		_c_integration_pass.add_child(_n_integration_pass_ui_system_2)
	add_child(_c_integration_pass)

