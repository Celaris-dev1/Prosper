extends Control
## Main menu screen with a start button.

signal start_game

@onready var start_button: Button = $StartButton

func _ready() -> void:
	start_button.pressed.connect(_on_start_button_pressed)

func _on_start_button_pressed() -> void:
	start_game.emit()

func show_menu() -> void:
	visible = true

func hide_menu() -> void:
	visible = false