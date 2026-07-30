extends Node

signal attack_input()
signal interact_input()

func _ready():
	Input.action_add_event(InputEventKey.new(), InputEventKey.new())
	Input.action_add_event(InputEventKey.new(), InputEventKey.new())

func _input(event: InputEvent):
	if event.is_action_pressed("attack"):
		attack_input.emit()
	elif event.is_action_pressed("interact"):
		interact_input.emit()