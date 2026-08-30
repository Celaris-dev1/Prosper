extends Control

signal start_game_requested

func _ready() -> void:
	# Center the start screen
	get_node("Title").position = Vector2(get_viewport_rect().size.x / 2, get_viewport_rect().size.y / 2 - 150)
	get_node("StartButton").position = Vector2(get_viewport_rect().size.x / 2 - 100, get_viewport_rect().size.y / 2 + 50)

func connect_signals(controller: Node) -> void:
	if controller.has_method("_on_start_game_requested"):
		controller.connect("start_game_requested", Callable(controller, "_on_start_game_requested"))

func _on_start_button_pressed() -> void:
	emit_signal("start_game_requested")