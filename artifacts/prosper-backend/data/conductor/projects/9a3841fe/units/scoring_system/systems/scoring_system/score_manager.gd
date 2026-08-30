extends Node

## Main score manager for the Iron Peaks game
## Tracks all scoring aspects and coordinates with other systems

class_name ScoreManager

signal score_changed(new_score: int)
signal gear_collected(gear_name: String, value: int)
signal high_score_added(player_name: String, score: int, level_id: String)
signal combo_updated(combo_count: int, multiplier: float)

@export var player_controller: Node
@export var level_system: Node

@onready var bonuses: ScoreBonuses = ScoreBonuses.new()
@onready var storage: ScoreStorage = ScoreStorage.new()

# Score state
var current_score: int = 0
var total_gear_value: int = 0
var gear_collected_count: int = 0
var level_start_time: float = 0.0
var level_optimal_time: float = 300.0  # 5 minutes default
var is_level_active: bool = false

# References to gear in the level
var gear_in_level: Array[Gear] = []

func _ready() -> void:
	# Connect to player signals if available
	if player_controller:
		pass  # Will be connected by the scene that instantiates this

	# Connect to level system signals if available
	if level_system:
		level_system.connect("level_started", _on_level_started)
		level_system.connect("level_completed", _on_level_completed)

func _on_level_started(level_id: String, optimal_time: float) -> void:
	is_level_active = true
	current_score = 0
	total_gear_value = 0
	gear_collected_count = 0
	level_start_time = Time.get_ticks_usec()
	level_optimal_time = optimal_time
	bonuses.reset_combo()

	# Reset all gear in level
	for gear in gear_in_level:
		gear.reset()

	emit_score_changed()

func _on_level_completed(level_id: String) -> void:
	if not is_level_active:
		return

	is_level_active = false

	# Calculate time bonus
	var completion_time: float = (Time.get_ticks_usec() - level_start_time) / 1000000.0
	var time_bonus: int = bonuses.calculate_time_bonus(completion_time, level_optimal_time)
	current_score += time_bonus

	# Calculate stamina bonus (would need player controller reference)
	# This is a placeholder - actual implementation would use player's stamina stats
	var stamina_used: float = 0.0
	var stamina_available: float = 100.0
	if player_controller and player_controller.has_method("get_stamina_used"):
		stamina_used = player_controller.get_stamina_used()
		stamina_available = player_controller.get_max_stamina()

	var stamina_bonus: int = bonuses.calculate_stamina_bonus(stamina_used, stamina_available)
	current_score += stamina_bonus

	emit_score_changed()

func add_gear(gear: Gear) -> void:
	if gear not in gear_in_level:
		gear_in_level.append(gear)

func collect_gear(gear: Gear) -> void:
	if not is_level_active:
		return

	var value: int = gear.collect()
	if value > 0:
		# Apply combo multiplier
		var time_since_last: float = 0.0
		if bonuses.last_gear_collect_time > 0:
			time_since_last = (Time.get_ticks_usec() - bonuses.last_gear_collect_time) / 1000000.0

		bonuses.update_combo(time_since_last)
		bonuses.last_gear_collect_time = Time.get_ticks_usec()

		var final_value: int = bonuses.apply_combo(value)
		current_score += final_value
		total_gear_value += value
		gear_collected_count += 1

		emit_score_changed()
		emit_gear_collected(gear.name, final_value)
		emit_combo_updated(bonuses.get_current_combo(), bonuses.get_combo_multiplier())

func add_score(points: int) -> void:
	if not is_level_active:
		return

	current_score += points
	emit_score_changed()

func get_current_score() -> int:
	return current_score

func get_gear_collected_count() -> int:
	return gear_collected_count

func get_total_gear_value() -> int:
	return total_gear_value

func get_combo_info() -> Dictionary:
	return {
		"current_combo": bonuses.get_current_combo(),
		"max_combo": bonuses.get_max_combo(),
		"multiplier": bonuses.get_combo_multiplier()
	}

func submit_high_score(player_name: String, level_id: String) -> bool:
	if not is_level_active:
		return false

	var completion_time: float = (Time.get_ticks_usec() - level_start_time) / 1000000.0
	var success: bool = storage.add_high_score(
		player_name,
		current_score,
		level_id,
		completion_time,
		gear_collected_count
	)

	if success:
		emit_high_score_added(player_name, current_score, level_id)

	return success

func get_high_scores_for_level(level_id: String) -> Array:
	return storage.get_high_scores_for_level(level_id)

func get_all_high_scores() -> Array:
	return storage.get_all_high_scores()

func emit_score_changed() -> void:
	score_changed.emit(current_score)