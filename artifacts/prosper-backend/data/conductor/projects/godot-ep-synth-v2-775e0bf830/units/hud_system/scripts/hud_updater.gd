extends RefCounted
class_name HUDUpdater

# HUDUpdater - Handles dynamic updates to the HUD based on game state changes
# Connects to signals from scoring_system, wave_manager, and player_controller

signal score_updated(new_score: int)
signal wave_changed(new_wave: int)
signal health_changed(new_health: int, max_health: int)
signal boss_timer_updated(remaining_time: float)
signal hud_visibility_changed(is_visible: bool)

# References to game systems (set externally)
@export var scoring_system: Node
@export var wave_manager: Node
@export var player_controller: Node

# Current HUD state
var current_score: int = 0
var current_wave: int = 0
var current_health: int = 100
var max_health: int = 100
var current_boss_timer: float = 0.0
var is_hud_visible: bool = true

func _ready() -> void:
	_setup_signal_connections()

func _setup_signal_connections() -> void:
	# Connect to scoring system
	if scoring_system:
		scoring_system.connect("score_changed", _on_score_changed.bind(current_score))

	# Connect to wave manager
	if wave_manager:
		wave_manager.connect("wave_started", _on_wave_started.bind(current_wave))
		wave_manager.connect("boss_spawned", _on_boss_spawned)
		wave_manager.connect("boss_defeated", _on_boss_defeated)

	# Connect to player controller
	if player_controller:
		player_controller.connect("health_changed", _on_health_changed.bind(current_health, max_health))

	# Initial state sync
	_sync_initial_state()

func _sync_initial_state() -> void:
	if scoring_system and scoring_system.has_method("get_score"):
		current_score = scoring_system.get_score()
		score_updated.emit(current_score)

	if wave_manager and wave_manager.has_method("get_current_wave"):
		current_wave = wave_manager.get_current_wave()
		wave_changed.emit(current_wave)

	if player_controller and player_controller.has_method("get_health"):
		var health_data = player_controller.get_health()
		current_health = health_data[0]
		max_health = health_data[1]
		health_changed.emit(current_health, max_health)

func _on_score_changed(new_score: int) -> void:
	current_score = new_score
	score_updated.emit(new_score)

func _on_wave_started(new_wave: int) -> void:
	current_wave = new_wave
	wave_changed.emit(new_wave)

func _on_boss_spawned() -> void:
	# Start boss timer updates
	if wave_manager and wave_manager.has_method("get_boss_timer"):
		current_boss_timer = wave_manager.get_boss_timer()
		boss_timer_updated.emit(current_boss_timer)

func _on_boss_defeated() -> void:
	current_boss_timer = 0.0
	boss_timer_updated.emit(current_boss_timer)

func _on_health_changed(new_health: int, new_max_health: int) -> void:
	current_health = new_health
	max_health = new_max_health
	health_changed.emit(new_health, new_max_health)

func toggle_hud_visibility() -> void:
	is_hud_visible = not is_hud_visible
	hud_visibility_changed.emit(is_hud_visible)

func set_hud_visibility(visible: bool) -> void:
	is_hud_visible = visible
	hud_visibility_changed.emit(visible)

func get_current_state() -> Dictionary:
	return {
		"score": current_score,
		"wave": current_wave,
		"health": current_health,
		"max_health": max_health,
		"boss_timer": current_boss_timer,
		"is_visible": is_hud_visible
	}