extends RefCounted
## Game Balance Constants for Godot Ep Synth V2
## Centralized tuning values for all gameplay systems.

# Player Ship
const PLAYER_BASE_HEALTH: float = 100.0
const PLAYER_BASE_SPEED: float = 200.0
const PLAYER_BASE_ACCELERATION: float = 1200.0
const PLAYER_BASE_FRICTION: float = 0.95
const PLAYER_BASE_DAMAGE: float = 10.0
const PLAYER_BASE_FIRE_RATE: float = 0.2  # seconds between shots
const PLAYER_BASE_SHOT_SPEED: float = 400.0
const PLAYER_BASE_SHOT_LIFETIME: float = 2.0
const PLAYER_HITBOX_RADIUS: float = 16.0
const PLAYER_INVULNERABILITY_DURATION: float = 1.5  # seconds after hit

# Upgrades (multiplicative unless noted)
const UPGRADE_HEALTH_MULT: float = 1.2
const UPGRADE_SPEED_MULT: float = 1.15
const UPGRADE_DAMAGE_MULT: float = 1.2
const UPGRADE_FIRE_RATE_MULT: float = 0.85  # lower = faster
const UPGRADE_SHOT_SPEED_MULT: float = 1.1
const UPGRADE_MAX: int = 5  # max upgrades per stat

# Enemy Base Stats
const ENEMY_BASE_HEALTH: float = 30.0
const ENEMY_BASE_DAMAGE: float = 5.0
const ENEMY_BASE_SPEED: float = 100.0
const ENEMY_BASE_SPAWN_DELAY: float = 1.0  # seconds between spawns in a wave
const ENEMY_HITBOX_RADIUS: float = 12.0

# Enemy Types
const ENEMY_TYPE_BASIC: String = "basic"
const ENEMY_TYPE_FAST: String = "fast"
const ENEMY_TYPE_TANK: String = "tank"
const ENEMY_TYPE_SNIPER: String = "sniper"

const ENEMY_TYPE_STATS: Dictionary = {
	ENEMY_TYPE_BASIC: {"health_mult": 1.0, "damage_mult": 1.0, "speed_mult": 1.0, "score": 100},
	ENEMY_TYPE_FAST: {"health_mult": 0.7, "damage_mult": 0.8, "speed_mult": 1.8, "score": 120},
	ENEMY_TYPE_TANK: {"health_mult": 2.5, "damage_mult": 1.5, "speed_mult": 0.6, "score": 150},
	ENEMY_TYPE_SNIPER: {"health_mult": 0.9, "damage_mult": 2.0, "speed_mult": 0.8, "score": 180}
}

# Wave System
const WAVE_BASE_ENEMY_COUNT: int = 5
const WAVE_ENEMY_COUNT_INCREMENT: int = 2
const WAVE_BASE_DURATION: float = 30.0  # seconds
const WAVE_DURATION_INCREMENT: float = 5.0
const WAVE_BASE_SPAWN_INTERVAL: float = 2.0  # seconds
const WAVE_SPAWN_INTERVAL_DECREMENT: float = 0.1
const WAVE_MIN_SPAWN_INTERVAL: float = 0.5
const WAVE_BETWEEN_DELAY: float = 5.0  # seconds before next wave starts

# Boss
const BOSS_HEALTH_MULT: float = 10.0
const BOSS_DAMAGE_MULT: float = 2.0
const BOSS_SPEED_MULT: float = 0.7
const BOSS_SPAWN_TIME: float = 60.0  # seconds into the game
const BOSS_RESPAWN_TIME: float = 120.0  # seconds after defeat
const BOSS_HITBOX_RADIUS: float = 32.0
const BOSS_SCORE: int = 1000

# Pickups
const PICKUP_SPAWN_CHANCE: float = 0.3  # chance per enemy death
const PICKUP_LIFETIME: float = 10.0  # seconds
const PICKUP_HITBOX_RADIUS: float = 8.0
const PICKUP_TYPES: Array = ["health", "speed", "damage", "fire_rate", "shot_speed"]
const PICKUP_HEALTH_AMOUNT: float = 25.0

# Economy
const SCORE_MULTIPLIER: float = 1.0
const SCORE_COMBO_THRESHOLD: float = 3.0  # seconds to chain kills
const SCORE_COMBO_MULTIPLIER: float = 1.5

# Visuals
const SCREEN_SHAKE_INTENSITY: float = 5.0
const SCREEN_SHAKE_DURATION: float = 0.1
const HIT_FLASH_DURATION: float = 0.1
const EXPLOSION_PARTICLES: int = 20
const EXPLOSION_DURATION: float = 0.5

# Audio
const MASTER_VOLUME: float = 0.8
const SFX_VOLUME: float = 0.7
const MUSIC_VOLUME: float = 0.5

func validate() -> bool:
	var errors: Array = []
	# Validate all constants are positive where expected
	if PLAYER_BASE_HEALTH <= 0:
		errors.append("PLAYER_BASE_HEALTH must be positive")
	if PLAYER_BASE_SPEED <= 0:
		errors.append("PLAYER_BASE_SPEED must be positive")
	if PLAYER_BASE_DAMAGE <= 0:
		errors.append("PLAYER_BASE_DAMAGE must be positive")
	if PLAYER_BASE_FIRE_RATE <= 0:
		errors.append("PLAYER_BASE_FIRE_RATE must be positive")
	if WAVE_BASE_ENEMY_COUNT <= 0:
		errors.append("WAVE_BASE_ENEMY_COUNT must be positive")
	if WAVE_BASE_DURATION <= 0:
		errors.append("WAVE_BASE_DURATION must be positive")
	if BOSS_SPAWN_TIME <= 0:
		errors.append("BOSS_SPAWN_TIME must be positive")
	if PICKUP_SPAWN_CHANCE < 0 or PICKUP_SPAWN_CHANCE > 1:
		errors.append("PICKUP_SPAWN_CHANCE must be between 0 and 1")

	if errors.size() > 0:
		for error in errors:
			print("Balance Validation Error: ", error)
		return false
	return true