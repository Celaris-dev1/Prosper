extends Node

class_name GameManager

# Assumes EventBus is an Autoload singleton named "EventBus" in Project Settings -> Autoload.
const SaveSystem = preload("res://scripts/game_manager/save_system.gd")
@onready var event_bus: Node = get_node_or_null("/root/EventBus")
var save_system: SaveSystem

var current_score: int = 0
var player_health: int = 3 # Example initial health
var current_level_id: String = ""
var game_state: int = GAME_STATE.MAIN_MENU
var player_name: String = "Player" # Default player name for high scores

enum GAME_STATE {
	MAIN_MENU,
	PLAYING,
	PAUSED,
	GAME_OVER,
	LEVEL_COMPLETE,
	VICTORY
}

func _ready() -> void:
	if event_bus == null:
		print_error("EventBus Autoload not found. Please add 'scripts/game_manager/event_bus.gd' as an Autoload named 'EventBus' in Project Settings.")
		set_process(false) # Disable processing if critical dependency is missing
		return

	save_system = SaveSystem.new()
	_connect_signals()
	print("GameManager initialized.")
	event_bus.emit_signal("show_main_menu")
	event_bus.emit_signal("update_ui_high_scores", save_system.get_high_scores())

func _connect_signals() -> void:
	event_bus.player_died.connect(_on_player_died)
	event_bus.player_health_changed.connect(_on_player_health_changed)
	event_bus.player_score_changed.connect(_on_player_score_changed)
	event_bus.player_gem_collected.connect(_on_player_gem_collected)
	event_bus.level_completed.connect(_on_level_completed)
	event_bus.game_restarted.connect(start_game) # Connect restart to start_game
	event_bus.game_paused.connect(pause_game)
	event_bus.game_unpaused.connect(unpause_game)

func start_game(level_id: String = "level_1") -> void:
	if game_state == GAME_STATE.PLAYING:
		return # Already playing

	current_score = 0
	player_health = 3 # Reset health for new game
	game_state = GAME_STATE.PLAYING
	current_level_id = level_id

	event_bus.emit_signal("game_started")
	event_bus.emit_signal("update_ui_health", player_health)
	event_bus.emit_signal("update_ui_score", current_score)
	event_bus.emit_signal("level_loaded", current_level_id) # LevelSystem should listen to this
	print("Game started. Loading level: %s" % current_level_id)
	get_tree().paused = false # Ensure game is unpaused

func pause_game() -> void:
	if game_state == GAME_STATE.PLAYING:
		game_state = GAME_STATE.PAUSED
		get_tree().paused = true
		event_bus.emit_signal("game_paused_ui")

func unpause_game() -> void:
	if game_state == GAME_STATE.PAUSED:
		game_state = GAME_STATE.PLAYING
		get_tree().paused = false
		event_bus.emit_signal("game_unpaused_ui")

func _on_player_died() -> void:
	game_state = GAME_STATE.GAME_OVER
	# Add high score when game over
	save_system.add_high_score(player_name, current_score)
	event_bus.emit_signal("update_ui_high_scores", save_system.get_high_scores())
	event_bus.emit_signal("game_over")
	get_tree().paused = true

func _on_player_health_changed(new_health: int) -> void:
	player_health = new_health
	event_bus.emit_signal("update_ui_health", player_health)
	if player_health <= 0:
		_on_player_died()

func _on_player_score_changed(new_score: int) -> void:
	current_score = new_score
	event_bus.emit_signal("update_ui_score", current_score)

func _on_player_gem_collected(gem_value: int) -> void:
	current_score += gem_value
	event_bus.emit_signal("update_ui_score", current_score)

func _on_level_completed(level_id: String) -> void:
	game_state = GAME_STATE.LEVEL_COMPLETE
	# Add high score when level completed
	save_system.add_high_score(player_name, current_score)
	event_bus.emit_signal("update_ui_high_scores", save_system.get_high_scores())
	event_bus.emit_signal("level_complete_ui", level_id)

func print_error(message: String) -> void:
	printerr(message)