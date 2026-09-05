extends Control
## Game over screen. Shows final score and offers restart/quit.

signal restart_pressed
signal quit_pressed

@onready var final_score_label: Label = $FinalScoreLabel
@onready var restart_button: Button = $RestartButton
@onready var quit_button: Button = $QuitButton

var _final_score: int = 0

func _ready() -> void:
	restart_button.pressed.connect(_on_restart_pressed)
	quit_button.pressed.connect(_on_quit_pressed)
	hide()

func show_game_over(final_score: int) -> void:
	_final_score = final_score
	final_score_label.text = "Final Score: %d" % _final_score
	show()
	restart_button.grab_focus()

func _on_restart_pressed() -> void:
	restart_pressed.emit()

func _on_quit_pressed() -> void:
	quit_pressed.emit()

func _unhandled_input(event: InputEvent) -> void:
	if not visible:
		return
	if event.is_action_pressed("ui_accept"):
		restart_button.grab_focus()
		restart_button.pressed.emit()
	elif event.is_action_pressed("ui_cancel"):
		quit_button.grab_focus()
		quit_button.pressed.emit()