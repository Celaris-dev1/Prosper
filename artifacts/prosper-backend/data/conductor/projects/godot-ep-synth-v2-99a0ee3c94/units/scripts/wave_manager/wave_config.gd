extends RefCounted

## Wave configuration constants and helper methods.
## Centralizes all wave-related tuning parameters.

# Wave timing (seconds)
const WAVE_PREP_TIME := 3.0
const WAVE_COOLDOWN_TIME := 2.0
const BOSS_INTRO_TIME := 5.0

# Wave counts
const TOTAL_REGULAR_WAVES := 5
const BOSS_WAVE_INDEX := 6

# Enemy spawn counts per wave (base values, scaled by difficulty)
const BASE_ENEMIES_PER_WAVE := 5
const ENEMY_COUNT_SCALE_PER_WAVE := 1.2
const MAX_ENEMIES_PER_WAVE := 20

# Spawn timing
const SPAWN_INTERVAL_BASE := 0.8
const SPAWN_INTERVAL_SCALE := 0.95  # Decreases per wave (faster spawning)

# Enemy types and their weights (higher = more likely)
enum EnemyType { SIMPLE, FAST, TANK, RANGED }
const ENEMY_TYPE_WEIGHTS := {
	EnemyType.SIMPLE: 50,
	EnemyType.FAST: 30,
	EnemyType.TANK: 15,
	EnemyType.RANGED: 5
}

# Difficulty scaling
const DIFFICULTY_INCREASE_PER_WAVE := 0.15

func get_enemy_count_for_wave(wave_number: int) -> int:
	var count := int(BASE_ENEMIES_PER_WAVE * pow(ENEMY_COUNT_SCALE_PER_WAVE, wave_number - 1))
	return min(count, MAX_ENEMIES_PER_WAVE)

func get_spawn_interval_for_wave(wave_number: int) -> float:
	var interval := SPAWN_INTERVAL_BASE * pow(SPAWN_INTERVAL_SCALE, wave_number - 1)
	return max(interval, 0.3)  # Minimum spawn interval

func get_difficulty_multiplier(wave_number: int) -> float:
	return 1.0 + (wave_number - 1) * DIFFICULTY_INCREASE_PER_WAVE

func is_boss_wave(wave_number: int) -> bool:
	return wave_number == BOSS_WAVE_INDEX

func get_random_enemy_type() -> EnemyType:
	var weights := []
	var total_weight := 0

	for type in ENEMY_TYPE_WEIGHTS:
		var weight := ENEMY_TYPE_WEIGHTS[type]
		weights.append(total_weight + weight)
		total_weight += weight

	var rand_val := randi() % total_weight
	for i in range(weights.size()):
		if rand_val < weights[i]:
			return i
	return EnemyType.SIMPLE