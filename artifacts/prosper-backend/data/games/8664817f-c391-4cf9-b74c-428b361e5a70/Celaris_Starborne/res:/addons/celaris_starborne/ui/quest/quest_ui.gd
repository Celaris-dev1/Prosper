extends CanvasLayer

@onready var main_frame = $MainFrame
@onready var progress_bar = $MainFrame/Progress

var config: ConfigResource

func _ready():
	config = preload("res://addons/celaris_starborne/resources/Config.tres")
	main_frame.visible = false

func show_quest():
	main_frame.visible = true

func hide_quest():
	main_frame.visible = false

func update_progress(progress: int):
	progress_bar.size.x = clamp(progress / 100.0, 0, 1)