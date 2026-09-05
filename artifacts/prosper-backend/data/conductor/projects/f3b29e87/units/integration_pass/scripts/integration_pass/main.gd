extends Node

const GAME_WORLD_SCENE := preload("res://scenes/game_world.tscn")
const UI_SCENE := preload("res://scenes/ui_layer.tscn")

var game_world: Node = null
var ui: Control = null

func _ready() -> void:
	_load_ui()

func _load_ui() -> void:
	ui = UI_SCENE.instantiate()
	add_child(ui)
	# Try to connect start_game signal if present
	if ui.has_signal("start_game"):
		ui.start_game.connect(_on_start_game)
	else:
		# If no signal, look for a button named "StartButton"
		var start_button: Button = ui.find_child("StartButton", true, false) as Button
		if start_button:
			start_button.pressed.connect(_on_start_game)
		else:
			# Fallback: start immediately
			_start_game()

func _on_start_game() -> void:
	_start_game()

func _start_game() -> void:
	if game_world:
		return
	game_world = GAME_WORLD_SCENE.instantiate()
	add_child(game_world)