extends Node

# Signals for global state changes
signal wave_started(wave_number: int)
signal wave_completed(wave_number: int)
signal score_updated(new_score: int)
signal player_died()
signal game_paused(paused: bool)

# Game State Variables
var current_wave: int = 1
var max_waves: int = 10
var score: int = 0
var xp: int = 0
var xp_to_next_level: int = 100
var player_level: int = 1
var active_ship_class: String = "Frigate"

# Wave Configuration
var enemies_spawned_this_wave: int = 0
var enemies_remaining_this_wave: int = 0

func _ready() -> void:
	# Initialize defaults if not saved
	if SaveManager.has_save():
		load_progress_from_save()
	else:
		reset_progress()

func reset_progress() -> void:
	current_wave = 1
	score = 0
	xp = 0
	player_level = 1
	active_ship_class = "Frigate"
	enemies_spawned_this_wave = 0
	enemies_remaining_this_wave = 0

func load_progress_from_save() -> void:
	var data = SaveManager.load_data()
	if data:
		current_wave = data.get("current_wave", 1)
		score = data.get("score", 0)
		xp = data.get("xp", 0)
		player_level = data.get("player_level", 1)
		active_ship_class = data.get("active_ship_class", "Frigate")
		emit_signal("score_updated", score)

func save_progress() -> void:
	SaveManager.save_data({
		"current_wave": current_wave,
		"score": score,
		"xp": xp,
		"player_level": player_level,
		"active_ship_class": active_ship_class
	})

func add_score(amount: int) -> void:
	score += amount
	emit_signal("score_updated", score)
	add_xp(amount // 2)

func add_xp(amount: int) -> void:
	xp += amount
	if xp >= xp_to_next_level:
		level_up()

func level_up() -> void:
	player_level += 1
	xp -= xp_to_next_level
	xp_to_next_level = int(xp_to_next_level * 1.5)
	print("Level Up! New Level: ", player_level)

func start_wave(wave_num: int) -> void:
	current_wave = wave_num
	enemies_spawned_this_wave = 0
	enemies_remaining_this_wave = 5 + wave_num * 2
	wave_started.emit(current_wave)

func enemy_killed() -> void:
	enemies_spawned_this_wave += 1
	add_score(50)
	if enemies_spawned_this_wave >= enemies_remaining_this_wave:
		end_wave()

func end_wave() -> void:
	wave_completed.emit(current_wave)
	if current_wave < max_waves:
		await get_tree().create_timer(3.0).timeout
		start_wave(current_wave + 1)
	else:
		game_over()

func game_over() -> void:
	save_progress()
	get_tree().change_scene_to_file("res://scenes/Main.tscn")

func pause_game(pause: bool) -> void:
	get_tree().paused = pause
	game_paused.emit(pause)