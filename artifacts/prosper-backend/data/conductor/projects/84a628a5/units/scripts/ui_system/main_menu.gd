class_name MainMenu
extends Control

signal start_game_pressed

@onready var start_button: Button = $StartButton

func _ready() -> void:
    if start_button:
        start_button.pressed.connect(_on_start_button_pressed)
    else:
        push_error("StartButton not found")

func _on_start_button_pressed() -> void:
    start_game_pressed.emit()