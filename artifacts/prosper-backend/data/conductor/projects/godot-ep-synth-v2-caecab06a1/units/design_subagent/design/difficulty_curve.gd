extends RefCounted
## Difficulty Curve System for Godot Ep Synth V2
## Handles wave scaling, enemy stat progression, and boss adjustments.

class_name DifficultyCurve

const Balance := preload("res://design/balance_constants.gd")

# Current game state
var current_wave: int = 0
var current_time: float = 0.0
var boss_active: bool = false
var boss_defeated_count: int = 0

## Calculate enemy stats for a given wave and enemy type
func get_enemy_stats(enemy_type: String, wave: int) -> Dictionary:
	var base_stats := Balance.ENEMY_TYPE_STATS.get(enemy_type, Balance.ENEMY_TYPE_STATS[Balance.ENEMY_TYPE_BASIC])
	var wave_multiplier := 1.0 + (wave * 0.1)  # 10% stronger per wave

	var stats: Dictionary = {
		"health": Balance.ENEMY_BASE_HEALTH * base_stats["health_mult"] * wave_multiplier,
		"damage": Balance.ENEMY_BASE_DAMAGE * base_stats["damage_mult"] * wave_multiplier,
		"speed": Balance.ENEMY_BASE_SPEED * base_stats["speed_mult"] * (1.0 + (wave * 0.05)),
		"score": base_stats["score"] * (1.0 + (wave * 0.2))
	}

	# Cap speed to prevent unreasonable values
	stats["speed"] = min(stats["speed"], Balance.ENEMY_BASE_SPEED * 3.0)
	return stats

## Calculate wave parameters for a given wave number
func get_wave_params(wave: int) -> Dictionary:
	var enemy_count := Balance.WAVE_BASE_ENEMY_COUNT + (wave * Balance.WAVE_ENEMY_COUNT_INCREMENT)
	var duration := Balance.WAVE_BASE_DURATION + (wave * Balance.WAVE_DURATION_INCREMENT)
	var spawn_interval := max(
		Balance.WAVE_BASE_SPAWN_INTERVAL - (wave * Balance.WAVE_SPAWN_INTERVAL_DECREMENT),
		Balance.WAVE_MIN_SPAWN_INTERVAL
	)

	# Cap enemy count to prevent performance issues
	enemy_count = min(enemy_count, 50)

	return {
		"enemy_count": enemy_count,
		"duration": duration,
		"spawn_interval": spawn_interval,
		"enemy_types": _get_wave_enemy_types(wave)
	}

## Determine which enemy types appear in a wave
func _get_wave_enemy_types(wave: int) -> Array:
	var types: Array = [Balance.ENEMY_TYPE_BASIC]

	if wave >= 3:
		types.append(Balance.ENEMY_TYPE_FAST)
	if wave >= 6:
		types.append(Balance.ENEMY_TYPE_TANK)
	if wave >= 10:
		types.append(Balance.ENEMY_TYPE_SNIPER)

	# After wave 15, all types are available
	if wave >= 15:
		return Balance.ENEMY_TYPE_STATS.keys()

	return types

## Calculate boss stats based on defeat count
func get_boss_stats() -> Dictionary:
	var defeat_multiplier := 1.0 + (boss_defeated_count * 0.3)  # 30% stronger per defeat

	return {
		"health": Balance.ENEMY_BASE_HEALTH * Balance.BOSS_HEALTH_MULT * defeat_multiplier,
		"damage": Balance.ENEMY_BASE_DAMAGE * Balance.BOSS_DAMAGE_MULT * defeat_multiplier,
		"speed": Balance.ENEMY_BASE_SPEED * Balance.BOSS_SPEED_MULT,
		"score": Balance.BOSS_SCORE * (1.0 + (boss_defeated_count * 0.5))
	}

## Check if boss should spawn at current time
func should_spawn_boss(time_elapsed: float) -> bool:
	var spawn_time := Balance.BOSS_SPAWN_TIME + (boss_defeated_count * Balance.BOSS_RESPAWN_TIME)
	return time_elapsed >= spawn_time and not boss_active

## Advance to next wave
func next_wave() -> void:
	current_wave += 1

## Set boss state
func set_boss_active(active: bool) -> void:
	boss_active = active
	if not active:
		boss_defeated_count += 1

## Reset curve for new game
func reset() -> void:
	current_wave = 0
	current_time = 0.0
	boss_active = false
	boss_defeated_count = 0

## Validate the difficulty curve produces reasonable values
func validate() -> bool:
	var errors: Array = []

	# Test wave 0
	var wave0 := get_wave_params(0)
	if wave0["enemy_count"] <= 0:
		errors.append("Wave 0 has no enemies")
	if wave0["duration"] <= 0:
		errors.append("Wave 0 has invalid duration")

	# Test wave 10
	var wave10 := get_wave_params(10)
	if wave10["enemy_count"] > 50:
		errors.append("Wave 10 enemy count exceeds cap")
	if wave10["spawn_interval"] < Balance.WAVE_MIN_SPAWN_INTERVAL:
		errors.append("Wave 10 spawn interval below minimum")

	# Test boss stats
	var boss0 := get_boss_stats()
	if boss0["health"] <= 0:
		errors.append("Boss health must be positive")

	# Test enemy stats
	var enemy_stats := get_enemy_stats(Balance.ENEMY_TYPE_BASIC, 0)
	if enemy_stats["health"] <= 0:
		errors.append("Basic enemy health must be positive")

	if errors.size() > 0:
		for error in errors:
			print("Difficulty Curve Validation Error: ", error)
		return false
	return true