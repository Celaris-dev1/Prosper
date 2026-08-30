## Difficulty Curve for Godot Ep Synth V2
## Implements scaling functions for all game elements based on wave number.

class_name DifficultyCurve

# Current wave number (1-based)
var current_wave: int = 1
var difficulty_multiplier: float = 1.0  # Set by game mode (easy/normal/hard)

## Calculate enemy health for current wave
func get_enemy_health() -> float:
	return (balance_constants.ENEMY_BASE_HEALTH +
		(balance_constants.ENEMY_HEALTH_SCALE_PER_WAVE * (current_wave - 1))) * difficulty_multiplier

## Calculate enemy speed for current wave
func get_enemy_speed() -> float:
	return (balance_constants.ENEMY_BASE_SPEED +
		(balance_constants.ENEMY_SPEED_SCALE_PER_WAVE * (current_wave - 1))) * difficulty_multiplier

## Calculate enemy damage for current wave
func get_enemy_damage() -> float:
	return (balance_constants.ENEMY_BASE_DAMAGE +
		(balance_constants.ENEMY_DAMAGE_SCALE_PER_WAVE * (current_wave - 1))) * difficulty_multiplier

## Calculate number of enemies in current wave
func get_wave_enemy_count() -> int:
	return int(balance_constants.WAVE_ENEMY_COUNT_BASE *
		(pow(balance_constants.WAVE_ENEMY_COUNT_SCALE, current_wave - 1)))

## Calculate boss health scaling based on wave (if boss appears at wave N)
func get_boss_health(wave_number: int) -> float:
	var base: float = balance_constants.BOSS_HEALTH
	var wave_scale: float = 1.0 + (0.1 * (wave_number - 1))  # 10% more per wave
	return base * wave_scale * difficulty_multiplier

## Calculate player stat upgrades (called when player collects pickup)
func get_upgraded_health(current_health: float, upgrade_level: int) -> float:
	return current_health * pow(balance_constants.PLAYER_HEALTH_UPGRADE_MULT, upgrade_level)

func get_upgraded_speed(current_speed: float, upgrade_level: int) -> float:
	return current_speed * pow(balance_constants.PLAYER_SPEED_UPGRADE_MULT, upgrade_level)

func get_upgraded_damage(current_damage: float, upgrade_level: int) -> float:
	return current_damage * pow(balance_constants.PLAYER_DAMAGE_UPGRADE_MULT, upgrade_level)

func get_upgraded_fire_rate(current_fire_rate: float, upgrade_level: int) -> float:
	return current_fire_rate * pow(balance_constants.PLAYER_FIRE_RATE_UPGRADE_MULT, upgrade_level)

func get_upgraded_shot_speed(current_shot_speed: float, upgrade_level: int) -> float:
	return current_shot_speed * pow(balance_constants.PLAYER_SHOT_SPEED_UPGRADE_MULT, upgrade_level)

## Set the current wave (called by game manager)
func set_wave(wave: int) -> void:
	current_wave = wave

## Set difficulty multiplier (called at game start)
func set_difficulty(multiplier: float) -> void:
	difficulty_multiplier = multiplier