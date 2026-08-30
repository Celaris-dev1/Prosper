## Balance Constants for Godot Ep Synth V2
## Centralized tuning values for game balance. Modify with caution.

# Player Ship
const PLAYER_BASE_HEALTH: float = 100.0
const PLAYER_BASE_SPEED: float = 200.0
const PLAYER_BASE_DAMAGE: float = 10.0
const PLAYER_BASE_FIRE_RATE: float = 0.2  # seconds between shots
const PLAYER_BASE_SHOT_SPEED: float = 400.0
const PLAYER_COLLISION_RADIUS: float = 16.0
const PLAYER_IFRAME_DURATION: float = 1.0  # invincibility after hit

# Player Upgrades (multiplicative)
const UPGRADE_HEALTH_MULT: float = 1.2
const UPGRADE_SPEED_MULT: float = 1.15
const UPGRADE_DAMAGE_MULT: float = 1.2
const UPGRADE_FIRE_RATE_MULT: float = 0.85  # lower = faster
const UPGRADE_MAX_LEVEL: int = 5

# Enemy Base Stats
const ENEMY_BASE_HEALTH: float = 30.0
const ENEMY_BASE_SPEED: float = 100.0
const ENEMY_BASE_DAMAGE: float = 5.0
const ENEMY_BASE_SCORE: int = 100

# Enemy Types
const ENEMY_TYPE_BASIC: String = "basic"
const ENEMY_TYPE_FAST: String = "fast"
const ENEMY_TYPE_TANK: String = "tank"
const ENEMY_TYPE_RANGED: String = "ranged"

# Enemy Type Modifiers
const ENEMY_MOD_BASIC: Dictionary = {"health": 1.0, "speed": 1.0, "damage": 1.0, "score": 1.0}
const ENEMY_MOD_FAST: Dictionary = {"health": 0.7, "speed": 1.8, "damage": 0.8, "score": 1.2}
const ENEMY_MOD_TANK: Dictionary = {"health": 2.5, "speed": 0.6, "damage": 1.5, "score": 1.5}
const ENEMY_MOD_RANGED: Dictionary = {"health": 0.9, "speed": 0.9, "damage": 1.2, "score": 1.3}

# Wave System
const WAVE_BASE_ENEMIES: int = 5
const WAVE_ENEMY_INCREMENT: int = 2
const WAVE_TYPE_DISTRIBUTION: Dictionary = {
	ENEMY_TYPE_BASIC: 0.6,
	ENEMY_TYPE_FAST: 0.2,
	ENEMY_TYPE_TANK: 0.15,
	ENEMY_TYPE_RANGED: 0.05
}
const WAVE_SPAWN_INTERVAL: float = 1.5  # seconds between enemy spawns
const WAVE_PREP_TIME: float = 5.0  # time between waves
const WAVE_BOSS_INTERVAL: int = 5  # boss every 5 waves

# Boss
const BOSS_BASE_HEALTH: float = 500.0
const BOSS_BASE_DAMAGE: float = 20.0
const BOSS_PHASE_THRESHOLD: float = 0.5  # health % to trigger phase 2
const BOSS_SPAWN_DELAY: float = 3.0  # delay before boss appears
const BOSS_DEFEAT_SCORE: int = 5000

# Pickups
const PICKUP_SPAWN_CHANCE: float = 0.3  # chance per enemy death
const PICKUP_DURATION: float = 10.0  # seconds before despawn
const PICKUP_MAGNET_RANGE: float = 150.0  # auto-collect range

# Economy
const SCORE_MULTIPLIER_INCREMENT: float = 0.1  # per wave
const SCORE_BASE_MULTIPLIER: float = 1.0

# Difficulty Scaling
const DIFFICULTY_EASY: String = "easy"
const DIFFICULTY_NORMAL: String = "normal"
const DIFFICULTY_HARD: String = "hard"
const DIFFICULTY_MODIFIERS: Dictionary = {
	DIFFICULTY_EASY: {"enemy_health": 0.8, "enemy_damage": 0.7, "player_health": 1.2},
	DIFFICULTY_NORMAL: {"enemy_health": 1.0, "enemy_damage": 1.0, "player_health": 1.0},
	DIFFICULTY_HARD: {"enemy_health": 1.3, "enemy_damage": 1.3, "player_health": 0.9}
}