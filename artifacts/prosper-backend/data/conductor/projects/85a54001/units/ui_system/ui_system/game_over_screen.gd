extends Control

signal restart_game

@onready var final_score_label: Label = $FinalScoreLabel
@onready var restart_button: Button = $RestartButton

func _ready() -> void:
    if restart_button:
        restart_button.pressed.connect(_on_restart_pressed)

func show_final_score(score: int) -> void:
    final_score_label.text = "Final Score: %d" % score
    visible = true

func _on_restart_pressed() -> void:
    emit_signal("restart_game")