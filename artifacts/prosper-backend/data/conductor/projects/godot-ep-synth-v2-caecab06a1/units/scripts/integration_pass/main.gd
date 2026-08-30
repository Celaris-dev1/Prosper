extends Node

# Main game controller - handles game state, scene transitions, and system integration
signal game_started
signal game_over
signal victory
signal hud_update(data)

enum GameState { MENU, PLAYING, PAUSED, GAME_OVER, VICTORY }

var game_state: GameState = GameState.MENU
var current_score: int = 0
var player_health: int = 100

# Node references
@onready var player: Node = $Player
@onready var hud: Node = $HUD
@onready var wave_manager: Node = $WaveManager
@onready var audio_system: Node = $AudioSystem

func _ready():
	# Initialize all systems
	_initialize_systems()
	# Connect signals
	_connect_signals()

func _initialize_systems():
	# Verify all critical nodes exist
	if not player:
		printerr("CRITICAL: Player node missing")
		queue_free()
	if not hud:
		printerr("CRITICAL: HUD node missing")
		queue_free()
	if not wave_manager:
		printerr("CRITICAL: WaveManager node missing")
		queue_free()

	# Initialize game state
	_update_game_state(GameState.MENU)

func _connect_signals():
	# Connect player signals
	if player:
		player.connect("health_changed", _on_player_health_changed)
		player.connect("died", _on_player_died)

	# Connect wave manager signals
	if wave_manager:
		wave_manager.connect("wave_complete", _on_wave_complete)
		wave_manager.connect("all_waves_complete", _on_all_waves_complete)

	# Connect HUD signals if they exist
	if hud:
		hud.connect("ready", _on_hud_ready)

func _on_game_start():
	_update_game_state(GameState.PLAYING)
	current_score = 0
	player_health = 100
	_update_hud({"score": current_score, "health": player_health})
	game_started.emit()

func _on_game_over():
	_update_game_state(GameState.GAME_OVER)
	game_over.emit()
	# Transition to game over scene
	get_tree().change_scene_to_file("res://scenes/game_over.tscn")

func _on_victory():
	_update_game_state(GameState.VICTORY)
	victory.emit()
	# Transition to victory scene
	get_tree().change_scene_to_file("res://scenes/victory.tscn")

func _on_player_health_changed(new_health: int):
	player_health = new_health
	_update_hud({"health": player_health})
	if player_health <= 0:
		_on_player_died()

func _on_player_died():
	_on_game_over()

func _on_wave_complete(wave_number: int):
	current_score += wave_number * 100
	_update_hud({"score": current_score})

func _on_all_waves_complete():
	_on_victory()

func _on_hud_ready():
	# HUD is ready to receive updates
	_update_hud({"score": current_score, "health": player_health})

func _update_game_state(new_state: GameState):
	game_state = new_state
	match game_state:
		GameState.MENU:
			pass # Menu state
		GameState.PLAYING:
			pass # Playing state
		GameState.PAUSED:
			pass # Paused state
		GameState.GAME_OVER:
			pass # Game over state
		GameState.VICTORY:
			pass # Victory state

func _update_hud(data: Dictionary):
	if hud:
		hud.set_meta("score", data.get("score", current_score))
		hud.set_meta("health", data.get("health", player_health))
		hud_update.emit(data)
	else:
		printerr("WARNING: HUD node not found, cannot update")

func _input(event):
	if event.is_action_pressed("ui_accept") and game_state == GameState.MENU:
		_on_game_start()
	if event.is_action_pressed("ui_cancel") and game_state == GameState.PLAYING:
		_update_game_state(GameState.PAUSED)
	if event.is_action_pressed("ui_accept") and game_state == GameState.PAUSED:
		_update_game_state(GameState.PLAYING)