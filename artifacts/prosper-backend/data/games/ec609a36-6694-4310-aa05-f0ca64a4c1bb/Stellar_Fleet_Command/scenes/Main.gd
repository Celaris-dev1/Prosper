extends Node2D

@onready var title_label: Label = $CanvasLayer/MainMenuPanel/VBoxContainer/TitleLabel
@onready var start_button: Button = $CanvasLayer/MainMenuPanel/VBoxContainer/StartButton
@onready var quit_button: Button = $CanvasLayer/MainMenuPanel/VBoxContainer/QuitButton

func _ready() -> void:
	title_label.add_theme_font_size_override("font_size", 44)
	title_label.add_theme_color_override("font_color", Color(0.9255, 0.9412, 0.9451))
	
	start_button.pressed.connect(_on_start_pressed)
	quit_button.pressed.connect(get_tree().quit)

func _on_start_pressed() -> void:
	# Load saved progression or defaults
	var max_wave = GameManager.SaveManager.get_max_wave()
	GameManager.current_wave = max_wave
	
	# Transition to BattleField
	get_tree().change_scene_to_file("res://scenes/Battlefield.tscn")