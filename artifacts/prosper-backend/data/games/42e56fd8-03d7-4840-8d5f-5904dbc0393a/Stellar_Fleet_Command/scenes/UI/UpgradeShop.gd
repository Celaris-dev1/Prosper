extends Control

@onready var panel := $PanelContainer
@onready var weapon_btn := $PanelContainer/VBoxContainer/WeaponUpgradeBtn
@onready var speed_btn := $PanelContainer/VBoxContainer/SpeedUpgradeBtn
@onready var close_btn := $PanelContainer/VBoxContainer/CloseButton

# Design Spec Colors
const COLOR_BG := Color("#2c3e5088")
const COLOR_PRIMARY := Color("#3498db")
const COLOR_SECONDARY := Color("#f1c40f")
const COLOR_TEXT := Color("#ecf0f1")

func _ready() -> void:
	panel.theme_override_styles/background = StyleBoxFlat.new()
	panel.theme_override_styles/background.bg_color = COLOR_BG
	
	weapon_btn.pressed.connect(_on_weapon_upgrade)
	speed_btn.pressed.connect(_on_speed_upgrade)
	close_btn.pressed.connect(_on_close)

func _on_weapon_upgrade() -> void:
	var cost := 100
	if GameManager.current_score >= cost:
		GameManager.current_score -= cost
		GameManager.score_updated.emit(GameManager.current_score)
		print("Weapon Upgraded!")
	else:
		print("Not enough credits!")

func _on_speed_upgrade() -> void:
	var cost := 150
	if GameManager.current_score >= cost:
		GameManager.current_score -= cost
		GameManager.score_updated.emit(GameManager.current_score)
		print("Speed Upgraded!")
	else:
		print("Not enough credits!")

func _on_close() -> void:
	hide()
	GameManager.game_paused.emit(false)

func show_shop() -> void:
	show()
	GameManager.game_paused.emit(true)