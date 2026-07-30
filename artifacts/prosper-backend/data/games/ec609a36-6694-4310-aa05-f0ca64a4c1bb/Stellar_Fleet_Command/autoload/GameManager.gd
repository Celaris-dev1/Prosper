extends Node

# Signals for decoupled UI updates
signal score_updated(new_score: int)
signal wave_started(wave_number: int)
signal wave_completed(wave_number: int)
signal game_over(victory: bool)
signal pause_toggled(is_paused: bool)

# Game State
var current_score: int = 0
var current_wave: int = 1
var max_waves: int = 10
var is_paused: bool = false
var is_game_active: bool = false

# Ship Configuration
var selected_ship_class: ShipClass = null
var equipped_weapons: Array[WeaponData] = []

func _ready() -> void:
	# Initialize default ship if none loaded
	if selected_ship_class == null:
		selected_ship_class = preload("res://scripts/Resources/ShipClass.gd").new()
		selected_ship_class.name = "Frigate"
		selected_ship_class.max_health = 100

func start_game(ship_class: ShipClass, weapons: Array[WeaponData]) -> void:
	selected_ship_class = ship_class
	equipped_weapons = weapons
	current_score = 0
	current_wave = 1
	is_game_active = true
	is_paused = false
	
	emit_signal("score_updated", current_score)
	start_next_wave()

func start_next_wave() -> void:
	wave_started.emit(current_wave)
	
	if current_wave > max_waves:
		end_game(true)
		return
		
	# Notify BattleField to spawn enemies
	get_tree().call_group("battlefield", "spawn_wave", current_wave)

func end_game(victory: bool) -> void:
	is_game_active = false
	game_over.emit(victory)
	get_tree().paused = true

func toggle_pause() -> void:
	is_paused = !is_paused
	get_tree().paused = is_paused
	pause_toggled.emit(is_paused)

func add_score(points: int) -> void:
	current_score += points
	score_updated.emit(current_score)

func complete_wave() -> void:
	wave_completed.emit(current_wave)
	current_wave += 1
	add_score(100) # Wave clear bonus
	await get_tree().create_timer(2.0).timeout
	start_next_wave()