class_name MainMenu
extends Control

signal start_game

func _ready() -> void:
	var vbox = VBoxContainer.new()
	vbox.set_anchors_preset(Control.PRESET_CENTER)
	add_child(vbox)
	
	var title = Label.new()
	title.text = "Pipeline Godot Gate Test"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	vbox.add_child(title)
	
	var start_button = Button.new()
	start_button.text = "Start Game"
	vbox.add_child(start_button)
	start_button.pressed.connect(_on_start_pressed)

func _on_start_pressed() -> void:
	start_game.emit()