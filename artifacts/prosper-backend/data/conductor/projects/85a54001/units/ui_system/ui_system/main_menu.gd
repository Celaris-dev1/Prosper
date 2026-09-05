extends Control

signal start_game

func _ready() -> void:
    var start_button = $StartButton
    if start_button:
        start_button.pressed.connect(_on_start_pressed)

func _on_start_pressed() -> void:
    emit_signal("start_game")