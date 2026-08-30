## Difficulty Curve for Godot Ep Synth V2
## Implements progressive difficulty scaling for waves, enemies, and boss fights.

class_name DifficultyCurve

# Current wave and difficulty settings
var current_wave: int = 0
var current_difficulty: String = BalanceConstants.DIFFICULTY_NORMAL
var score_multiplier: float = BalanceConstants.SCORE_BASE_MULTIPLIER

# Modifiers from balance constants
const BalanceConstants := preload("res://design/balance_constants.gd")

func _init(difficulty: String = BalanceConstants.DIFFICULTY_NORMAL) -> void:
	current_difficulty = difficulty
	score_multiplier = BalanceConstants.SCORE_BASE_MULTIPLIER
	current_wave = 0

## Get enemy stats for current wave and type
func get_enemy_stats(enemy_type: String) -> Dictionary:
	var base_stats: Dictionary
	match enemy_type:
		BalanceConstants.ENEMY_TYPE_BASIC:
			base_stats = BalanceConstants.ENEMY_MOD_BASIC
		BalanceConstants.ENEMY_TYPE_FAST:
			base_stats = BalanceConstants.ENEMY_MOD_FAST
		BalanceConstants.ENEMY_TYPE_TANK:
			base_stats = BalanceConstants.ENEMY_MOD_TANK
		BalanceConstants.ENEMY_TYPE_RANGED:
			base_stats = BalanceConstants.ENEMY_MOD_RANGED
		_:
			base_stats = BalanceConstants.ENEMY_MOD_BASIC

	var difficulty_mods := BalanceConstants.DIFFICULTY_MODIFIERS[current_difficulty]
	var wave_scale := 1.0 + (current_wave * 0.05)  # 5% per wave
	wave_scale = min(wave_scale, 3.0)  # cap at 3x

	var stats: Dictionary = {
		"health": BalanceConstants.ENEMY_BASE_HEALTH * base_stats["health"] * difficulty_mods["enemy_health"] * wave_scale,
		"speed": BalanceConstants.ENEMY_BASE_SPEED * base_stats["speed"],
		"damage": BalanceConstants.ENEMY_BASE_DAMAGE * base_stats["damage"] * difficulty_mods["enemy_damage"] * wave_scale,
		"score": int(BalanceConstants.ENEMY_BASE_SCORE * base_stats["score"] * score_multiplier)
	}
	return stats

## Get boss stats for current wave
func get_boss_stats() -> Dictionary:
	var boss_wave := current_wave / BalanceConstants.WAVE_BOSS_INTERVAL
	var wave_scale := 1.0 + (boss_wave * 0.2)  # 20% per boss interval
	wave_scale = min(wave_scale, 5.0)  # cap at 5x

	var difficulty_mods := BalanceConstants.DIFFICULTY_MODIFIERS[current_difficulty]

	var stats: Dictionary = {
		"health": BalanceConstants.BOSS_BASE_HEALTH * difficulty_mods["enemy_health"] * wave_scale,
		"damage": BalanceConstants.BOSS_BASE_DAMAGE * difficulty_mods["enemy_damage"] * wave_scale,
		"score": int(BalanceConstants.BOSS_DEFEAT_SCORE * score_multiplier)
	}
	return stats

## Get player stats with current upgrades
func get_player_stats(upgrade_levels: Dictionary) -> Dictionary:
	var difficulty_mods := BalanceConstants.DIFFICULTY_MODIFIERS[current_difficulty]

	var health_mult := pow(BalanceConstants.UPGRADE_HEALTH_MULT, upgrade_levels.get("health", 0))
	var speed_mult := pow(BalanceConstants.UPGRADE_SPEED_MULT, upgrade_levels.get("speed", 0))
	var damage_mult := pow(BalanceConstants.UPGRADE_DAMAGE_MULT, upgrade_levels.get("damage", 0))
	var fire_rate_mult := pow(BalanceConstants.UPGRADE_FIRE_RATE_MULT, upgrade_levels.get("fire_rate", 0))

	return {
		"health": BalanceConstants.PLAYER_BASE_HEALTH * health_mult * difficulty_mods["player_health"],
		"speed": BalanceConstants.PLAYER_BASE_SPEED * speed_mult,
		"damage": BalanceConstants.PLAYER_BASE_DAMAGE * damage_mult,
		"fire_rate": BalanceConstants.PLAYER_BASE_FIRE_RATE * fire_rate_mult,
		"shot_speed": BalanceConstants.PLAYER_BASE_SHOT_SPEED
	}

## Advance to next wave
func next_wave() -> void:
	current_wave += 1
	score_multiplier += BalanceConstants.SCORE_MULTIPLIER_INCREMENT

## Reset for new game
func reset(difficulty: String = current_difficulty) -> void:
	current_wave = 0
	current_difficulty = difficulty
	score_multiplier = BalanceConstants.SCORE_BASE_MULTIPLIER