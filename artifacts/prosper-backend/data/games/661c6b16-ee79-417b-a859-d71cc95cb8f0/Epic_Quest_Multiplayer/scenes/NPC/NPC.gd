extends StaticBody2D

signal dialogue_requested(npc_name: String, lines: Array[String])

@export var npc_name: String = "Merchant"
@export var dialogue_lines: Array[String] = ["Hello traveler!", "Do you need supplies?"]

func _ready() -> void:
	var area = $DialogueTrigger
	area.body_entered.connect(_on_body_entered)

func _on_body_entered(body: Node) -> void:
	if body.is_in_group("player"):
		show_dialogue()

func show_dialogue() -> void:
	dialogue_requested.emit(npc_name, dialogue_lines)

func interact() -> void:
	show_dialogue()