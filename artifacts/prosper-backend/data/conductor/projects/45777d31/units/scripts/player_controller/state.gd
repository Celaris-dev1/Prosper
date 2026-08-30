extends RefCounted

var state_name: String
var player: CharacterBody2D

func _init(p_player: CharacterBody2D, p_state_name: String) -> void:
	state_name = p_state_name
	player = p_player

func enter() -> void:
	pass

func exit() -> void:
	pass

func update(delta: float) -> void:
	pass

func physics_update(delta: float) -> void:
	pass

func handle_input() -> void:
	pass

func can_exit() -> bool:
	return true

func get_name() -> String:
	return state_name