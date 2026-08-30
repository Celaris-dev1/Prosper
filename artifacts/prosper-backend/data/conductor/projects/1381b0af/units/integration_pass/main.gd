extends Node

var game_manager
var ui_system
var core_gameplay

func _ready():
	# Create systems
	game_manager = GameManager.new()
	add_child(game_manager)
	ui_system = UISystem.new()
	add_child(ui_system)
	core_gameplay = CoreGameplay.new()
	add_child(core_gameplay)
	# Connect core_gameplay to game_manager
	core_gameplay.game_manager = game_manager
	# Connect UI to game_manager signals
	game_manager.score_changed.connect(ui_system.update_score)
	game_manager.lives_changed.connect(ui_system.update_lives)
	game_manager.game_over.connect(ui_system.show_game_over)
	game_manager.game_won.connect(ui_system.show_game_won)
	# Start game
	game_manager.start_game()