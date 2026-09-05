class_name GameOver
extends Control

signal restart_game_pressed

@onready var final_score_label: Label = $FinalScoreLabel
@onready var restart_button: Button = $RestartButton

func _ready() -> void:
    if restart_button:
        restart_button.pressed.connect(_on_restart_button_pressed)
    else:
        push_error("RestartButton not found")

func set_final_score(score: int) -> void:
    if final_score_label:
        final_score_label.text = "Final Score: %d" % score

func _on_restart_button_pressed() -> void:
    restart_game_pressed.emit()