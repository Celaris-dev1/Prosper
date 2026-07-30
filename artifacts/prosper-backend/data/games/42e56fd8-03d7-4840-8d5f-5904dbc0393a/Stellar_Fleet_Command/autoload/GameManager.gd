extends Node

# Signals for cross-node communication
signal score_updated(new_score: int)
signal wave_started(wave_number: int)
signal wave_completed(wave_number: int)
signal player_respawned()
signal game_paused(is_paused: bool)

# Game State
var current_score: int = 0
var current_wave: int = 1
var max_waves: int = 10
var is_game_active: bool = false
var is_game_over: bool = false

# Ship Management
var active_ships: Array[Node] = []

func _ready() -> void:
	# Initialize default state
	current_score = 0
	current_wave = 1
	is_game_active = false
	is_game_over = false

func add_score(amount: int) -> void:
	current_score += amount
	score_updated.emit(current_score)

func start_wave(wave_num: int) -> void:
	current_wave = wave_num
	wave_started.emit(current_wave)
	is_game_active = true

func complete_wave() -> void:
	wave_completed.emit(current_wave)
	if current_wave >= max_waves:
		end_game(true)
	else:
		current_wave += 1

func end_game(victory: bool) -> void:
	is_game_active = false
	is_game_over = true
	game_paused.emit(true)
	print("Game Over - Victory:", victory)

func reset_game() -> void:
	current_score = 0
	current_wave = 1
	is_game_active = false
	is_game_over = false
	active_ships.clear()