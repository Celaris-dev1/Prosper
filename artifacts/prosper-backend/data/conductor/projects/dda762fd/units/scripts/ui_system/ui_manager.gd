extends Node
## Central UI manager that controls HUD, main menu, and game over screens.

signal game_start_requested
signal game_restart_requested

@onready var hud: CanvasLayer = $HUD
@onready var main_menu: Control = $MainMenu
@onready var game_over: Control = $GameOver

func _ready() -> void:
	main_menu.start_game.connect(_on_main_menu_start_game)
	game_over.restart_game.connect(_on_game_over_restart_game)
	show_main_menu()

func show_main_menu() -> void:
	hud.hide_hud()
	main_menu.show_menu()
	game_over.hide_game_over()

func show_game() -> void:
	main_menu.hide_menu()
	game_over.hide_game_over()
	hud.show_hud()

func show_game_over(final_score: int) -> void:
	hud.hide_hud()
	main_menu.hide_menu()
	game_over.show_game_over(final_score)

func update_score(score: int) -> void:
	hud.set_score(score)

func update_lives(lives: int) -> void:
	hud.set_lives(lives)

func _on_main_menu_start_game() -> void:
	game_start_requested.emit()
	show_game()

func _on_game_over_restart_game() -> void:
	game_restart_requested.emit()
	show_game()