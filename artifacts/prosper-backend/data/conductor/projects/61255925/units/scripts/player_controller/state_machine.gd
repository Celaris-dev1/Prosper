extends RefCounted

class_name StateMachine

signal state_changed(old_state: String, new_state: String)

var current_state: String = ""
var states: Dictionary = {}
var _owner: Node = null

func _init(owner: Node) -> void:
	_owner = owner

func add_state(name: String, state: Node) -> void:
	states[name] = state
	if current_state == "":
		current_state = name
		state.enter()
		emit_signal("state_changed", "", name)

func change_state(new_state: String) -> void:
	if not states.has(new_state):
		return
	if new_state == current_state:
		return
	states[current_state].exit()
	var old_state = current_state
	current_state = new_state
	states[current_state].enter()
	emit_signal("state_changed", old_state, current_state)

func update(delta: float) -> void:
	if states.has(current_state):
		states[current_state].update(delta)

func physics_update(delta: float) -> void:
	if states.has(current_state):
		states[current_state].physics_update(delta)