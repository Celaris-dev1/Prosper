extends Control

@onready var health_bar := $PanelContainer/HealthBar
@onready var score_label := $PanelContainer/ScoreLabel
@onready var level_label := $PanelContainer/LevelLabel
@onready var pause_menu := $PauseMenu
@onready var resume_btn := $PauseMenu/VBoxContainer/ResumeButton
@onready var quit_btn := $PauseMenu/VBoxContainer/QuitButton

# Design Spec Colors
const COLOR_BG := Color("#2c3e5088")
const COLOR_TEXT := Color("#ecf0f1")
const COLOR_DANGER := Color("#e74c3c")
const COLOR_SUCCESS := Color("#2ecc71")

func _ready() -> void:
	resume_btn.pressed.connect(_on_resume_pressed)
	quit_btn.pressed.connect(_on_quit_pressed)
	
	# Set initial theme colors
	$PanelContainer.theme_override_styles/background = StyleBoxFlat.new()
	$PanelContainer.theme_override_styles/background.bg_color = COLOR_BG
	
	pause_menu.theme_override_styles/background = StyleBoxFlat.new()
	pause_menu.theme_override_styles/background.bg_color = COLOR_BG

func update_health(current: int, max_val: int) -> void:
	health_bar.max_value = max_val
	health_bar.value = current
	
	if current < max_val * 0.3:
		health_bar.fill_color = COLOR_DANGER
	else:
		health_bar.fill_color = COLOR_SUCCESS

func update_score(score: int) -> void:
	score_label.text = "SCORE: %d" % score

func update_wave(wave: int) -> void:
	level_label.text = "WAVE: %d" % wave

func show_pause() -> void:
	pause_menu.visible = true
	get_tree().paused = true

func hide_pause() -> void:
	pause_menu.visible = false
	get_tree().paused = false

func _on_resume_pressed() -> void:
	hide_pause()

func _on_quit_pressed() -> void:
	get_tree().change_scene_to_file("res://scenes/MainMenu.tscn")