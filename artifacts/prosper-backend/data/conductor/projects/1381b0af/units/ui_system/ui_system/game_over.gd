class_name GameOver
extends Control

signal restart_game

var final_score_label: Label

func _ready() -> void:
	var vbox = VBoxContainer.new()
	vbox.set_anchors_preset(Control.PRESET_CENTER)
	add_child(vbox)
	
	var title = Label.new()
	title.text = "Game Over"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(title)
	
	final_score_label = Label.new()
	final_score_label.text = "Final Score: 0"
	final_score_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(final_score_label)
	
	var restart_button = Button.new()
	restart_button.text = "Restart"
	vbox.add_child(restart_button)
	restart_button.pressed.connect(_on_restart_pressed)

func set_final_score(score: int) -> void:
	final_score_label.text = "Final Score: %d" % score

func _on_restart_pressed() -> void:
	restart_game.emit()