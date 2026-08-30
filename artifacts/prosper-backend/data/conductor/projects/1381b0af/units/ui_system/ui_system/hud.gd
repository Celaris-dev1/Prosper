class_name HUD
extends CanvasLayer

signal pause_requested

var score_label: Label
var lives_label: Label
var pause_button: Button

func _ready() -> void:
	var root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(root)
	
	var vbox = VBoxContainer.new()
	vbox.set_anchors_preset(Control.PRESET_TOP_LEFT)
	vbox.position = Vector2(10, 10)
	root.add_child(vbox)
	
	score_label = Label.new()
	score_label.text = "Score: 0"
	vbox.add_child(score_label)
	
	lives_label = Label.new()
	lives_label.text = "Lives: 3"
	vbox.add_child(lives_label)
	
	pause_button = Button.new()
	pause_button.text = "Pause"
	vbox.add_child(pause_button)
	pause_button.pressed.connect(_on_pause_pressed)

func update_score(score: int) -> void:
	score_label.text = "Score: %d" % score

func update_lives(lives: int) -> void:
	lives_label.text = "Lives: %d" % lives

func _on_pause_pressed() -> void:
	pause_requested.emit()