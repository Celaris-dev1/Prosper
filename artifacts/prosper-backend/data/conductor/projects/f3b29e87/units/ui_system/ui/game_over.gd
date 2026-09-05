extends Control

signal restart_pressed
signal quit_pressed

@onready var final_score_label: Label = $FinalScoreLabel
@onready var restart_button: Button = $RestartButton
@onready var quit_button: Button = $QuitButton

func _ready() -> void:
	restart_button.pressed.connect(_on_restart_pressed)
	quit_button.pressed.connect(_on_quit_pressed)

func set_final_score(score: int) -> void:
	final_score_label.text = "Final Score: %d" % score

func _on_restart_pressed() -> void:
	emit_signal("restart_pressed")

func _on_quit_pressed() -> void:
	emit_signal("quit_pressed")