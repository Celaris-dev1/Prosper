extends RefCounted

# Wave Manager Constants
# Centralized configuration for wave system

# Wave progression thresholds
const WAVE_BOSS_TRIGGER := 5
const BOSS_COOLDOWN_SECONDS := 30.0
const WAVE_SKIP_COOLDOWN := 5.0

# Default wave settings
const DEFAULT_WAVE_DURATION := 30.0
const DEFAULT_SPAWN_INTERVAL := 1.0
const DEFAULT_ENEMY_COUNT_MULTIPLIER := 1.0
const DEFAULT_ENEMY_SPEED_MULTIPLIER := 1.0

# Enemy type validation
const VALID_ENEMY_TYPES := ["basic", "fast", "tank", "shooter"]

# Wave state
enum WaveState {
	IDLE,
	RUNNING,
	COMPLETED,
	BOSS,
	COOLDOWN
}

# Spawn mode
enum SpawnMode {
	SEQUENTIAL,
	RANDOM,
	ALL_AT_ONCE
}