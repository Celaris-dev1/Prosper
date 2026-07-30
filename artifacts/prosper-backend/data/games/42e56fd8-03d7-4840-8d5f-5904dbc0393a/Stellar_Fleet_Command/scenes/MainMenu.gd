extends Control

@onready var start_btn := $VBoxContainer/StartButton
@onready var load_btn := $VBoxContainer/LoadButton
@onready var exit_btn := $VBoxContainer/ExitButton

# Design Spec Colors
const COLOR_BG := Color("#2c3e5088")
const COLOR_PRIMARY := Color("#3498db")
const COLOR_TEXT := Color("#ecf0f1")

func _ready() -> void:
	start_btn.pressed.connect(_on_start_pressed)
	load_btn.pressed.connect(_on_load_pressed)
	exit_btn.pressed.connect(_on_exit_pressed)

func _on_start_pressed() -> void:
	SaveManager.save_game({})
	get_tree().change_scene_to_file("res://scenes/GameWorld.tscn")

func _on_load_pressed() -> void:
	SaveManager.load_game()
	get_tree().change_scene_to_file("res://scenes/GameWorld.tscn")

func _on_exit_pressed() -> void:
	get_tree().quit()
```