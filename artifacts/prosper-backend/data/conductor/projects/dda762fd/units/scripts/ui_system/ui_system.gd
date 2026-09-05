class_name UISystem
extends Node

## Main UI controller. Manages screens (menu, HUD, game over) and
## relays signals between game logic and UI elements.

const HUD = preload("res://scripts/ui_system/hud.gd")
signal game_start_requested
signal game_restart_requested
signal game_quit_requested

enum Screen { MENU, HUD, GAME_OVER }

var current_screen: Screen = Screen.MENU

@onready var menu_screen: Control = $MenuScreen
@onready var hud_screen: Control = $HudScreen
@onready var game_over_screen: Control = $GameOverScreen

func _ready() -> void:
	# Connect to game signals (assuming GameManager autoload exists)
	if Engine.has_singleton("GameManager"):
		var game_manager = Engine.get_singleton("GameManager")
		game_manager.score_updated.connect(_on_score_updated)
		game_manager.game_over.connect(_on_game_over)
		game_manager.game_started.connect(_on_game_started)
	else:
		push_warning("GameManager singleton not found; UI will not receive game signals.")

	# Start with menu
	show_screen(Screen.MENU)

func show_screen(screen: Screen) -> void:
	current_screen = screen
	menu_screen.visible = (screen == Screen.MENU)
	hud_screen.visible = (screen == Screen.HUD)
	game_over_screen.visible = (screen == Screen.GAME_OVER)

func _on_score_updated(new_score: int) -> void:
	if current_screen == Screen.HUD:
		hud_screen.update_score(new_score)

func _on_game_over(final_score: int) -> void:
	game_over_screen.set_final_score(final_score)
	show_screen(Screen.GAME_OVER)

func _on_game_started() -> void:
	show_screen(Screen.HUD)

func _unhandled_input(event: InputEvent) -> void:
	# Menu navigation with keyboard/controller
	if current_screen == Screen.MENU:
		if event.is_action_pressed("ui_accept"):
			game_start_requested.emit()
		elif event.is_action_pressed("ui_cancel"):
			game_quit_requested.emit()
	elif current_screen == Screen.GAME_OVER:
		if event.is_action_pressed("ui_accept"):
			game_restart_requested.emit()
		elif event.is_action_pressed("ui_cancel"):
			game_quit_requested.emit()