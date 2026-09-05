extends Control

## Main menu screen. Handles start and quit actions.

signal start_game
signal quit_game

@onready var start_button: Button = $StartButton
@onready var quit_button: Button = $QuitButton

func _ready() -> void:
	start_button.pressed.connect(_on_start_pressed)
	quit_button.pressed.connect(_on_quit_pressed)

func _on_start_pressed() -> void:
	start_game.emit()

func _on_quit_pressed() -> void:
	quit_game.emit()

func _unhandled_input(event: InputEvent) -> void:
	# Allow keyboard/controller navigation
	if event.is_action_pressed("ui_accept"):
		start_game.emit()
	elif event.is_action_pressed("ui_cancel"):
		quit_game.emit()