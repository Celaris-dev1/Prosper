class_name UIManager
extends Node

signal game_start_requested
signal game_restart_requested
signal game_pause_toggled

var hud: HUD
var main_menu: MainMenu
var game_over: GameOver

func _ready() -> void:
	hud = HUD.new()
	add_child(hud)
	hud.hide()
	
	main_menu = MainMenu.new()
	add_child(main_menu)
	
	game_over = GameOver.new()
	add_child(game_over)
	game_over.hide()
	
	main_menu.start_game.connect(_on_start_game)
	game_over.restart_game.connect(_on_restart_game)
	hud.pause_requested.connect(_on_pause_requested)

func bind_game(game_node: Node) -> void:
	if game_node.has_signal("score_changed"):
		game_node.score_changed.connect(hud.update_score)
	if game_node.has_signal("lives_changed"):
		game_node.lives_changed.connect(hud.update_lives)
	if game_node.has_signal("game_over"):
		game_node.game_over.connect(_on_game_over)

func show_main_menu() -> void:
	main_menu.show()
	hud.hide()
	game_over.hide()

func show_hud() -> void:
	main_menu.hide()
	hud.show()
	game_over.hide()

func show_game_over(final_score: int) -> void:
	main_menu.hide()
	hud.hide()
	game_over.set_final_score(final_score)
	game_over.show()

func _on_start_game() -> void:
	show_hud()
	game_start_requested.emit()

func _on_restart_game() -> void:
	show_hud()
	game_restart_requested.emit()

func _on_pause_requested() -> void:
	game_pause_toggled.emit()

func _on_game_over(final_score: int) -> void:
	show_game_over(final_score)