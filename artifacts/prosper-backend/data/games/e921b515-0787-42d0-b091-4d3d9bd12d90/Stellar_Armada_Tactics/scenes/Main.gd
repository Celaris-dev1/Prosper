extends Node2D

@onready var start_button: Button = $CanvasLayer/MenuContainer/StartButton
@onready var load_button: Button = $CanvasLayer/MenuContainer/LoadButton
@onready var quit_button: Button = $CanvasLayer/MenuContainer/QuitButton

func _ready() -> void:
	_apply_theme()
	start_button.pressed.connect(_on_start_pressed)
	load_button.pressed.connect(_on_load_pressed)
	quit_button.pressed.connect(_on_quit_pressed)

func _apply_theme() -> void:
	var bg_style := StyleBoxFlat.new()
	bg_style.bg_color = Color("#34495e") # Surface
	bg_style.corner_radius_top_left = 10
	bg_style.corner_radius_top_right = 10
	bg_style.corner_radius_bottom_left = 10
	bg_style.corner_radius_bottom_right = 10
	
	for btn in [start_button, load_button, quit_button]:
		btn.add_theme_stylebox_override("normal", bg_style)
		btn.add_theme_stylebox_override("hover", bg_style)
		btn.add_theme_stylebox_override("pressed", bg_style)
		btn.theme_override_colors/font_color = Color("#ecf0f1") # Text
		btn.theme_override_colors/font_color_hover = Color("#3498db") # Primary

func _on_start_pressed() -> void:
	GameManager.reset_progress()
	get_tree().change_scene_to_file("res://scenes/GameWorld.tscn")

func _on_load_pressed() -> void:
	if SaveManager.has_save():
		get_tree().change_scene_to_file("res://scenes/GameWorld.tscn")
	else:
		print("No save found.")

func _on_quit_pressed() -> void:
	get_tree().quit()