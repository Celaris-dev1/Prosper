extends Node
# Manages UI screens: main menu, HUD, game over.
# Expects child nodes: MainMenu (Control), HUD (CanvasLayer), GameOver (Control).

signal game_start_requested
signal game_restart_requested

@onready var main_menu: Control = $MainMenu
@onready var hud: CanvasLayer = $HUD
@onready var game_over: Control = $GameOver

func _ready() -> void:
	# Connect signals from menu and game over.
	main_menu.start_game.connect(_on_start_game)
	main_menu.quit_game.connect(_on_quit_game)
	game_over.restart_game.connect(_on_restart_game)
	game_over.main_menu.connect(_on_main_menu)
	# Start with main menu visible.
	show_main_menu()

func show_main_menu() -> void:
	main_menu.visible = true
	hud.visible = false
	game_over.visible = false

func show_hud() -> void:
	main_menu.visible = false
	hud.visible = true
	game_over.visible = false

func show_game_over(final_score: int) -> void:
	main_menu.visible = false
	hud.visible = false
	game_over.visible = true
	game_over.set_final_score(final_score)

func connect_to_game(game_node: Node) -> void:
	# Connect HUD to game signals.
	hud.connect_to_game(game_node)
	# Connect game over signal.
	if game_node.has_signal("game_over"):
		game_node.game_over.connect(show_game_over)

func _on_start_game() -> void:
	show_hud()
	game_start_requested.emit()

func _on_quit_game() -> void:
	get_tree().quit()

func _on_restart_game() -> void:
	show_hud()
	game_restart_requested.emit()

func _on_main_menu() -> void:
	show_main_menu()