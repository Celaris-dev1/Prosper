extends Control
## Game over screen with a restart button.

signal restart_game

@onready var final_score_label: Label = $FinalScoreLabel
@onready var restart_button: Button = $RestartButton

func _ready() -> void:
	restart_button.pressed.connect(_on_restart_button_pressed)

func _on_restart_button_pressed() -> void:
	restart_game.emit()

func show_game_over(final_score: int) -> void:
	final_score_label.text = "Final Score: %d" % final_score
	visible = true

func hide_game_over() -> void:
	visible = false