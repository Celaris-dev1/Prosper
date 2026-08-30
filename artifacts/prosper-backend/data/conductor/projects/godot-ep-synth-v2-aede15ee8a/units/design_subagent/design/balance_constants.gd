## Balance Constants for Godot Ep Synth V2
## All values are tuned for a 10-minute arena session with 5 waves + boss.

# Player Base Stats
const PLAYER_BASE_HEALTH: float = 100.0
const PLAYER_BASE_SPEED: float = 200.0
const PLAYER_BASE_DAMAGE: float = 10.0
const PLAYER_BASE_FIRE_RATE: float = 0.2  # seconds between shots
const PLAYER_BASE_SHOT_SPEED: float = 300.0
const PLAYER_BASE_SHOT_LIFETIME: float = 2.0

# Player Upgrade Scaling (multiplicative)
const PLAYER_HEALTH_UPGRADE_MULT: float = 1.2
const PLAYER_SPEED_UPGRADE_MULT: float = 1.15
const PLAYER_DAMAGE_UPGRADE_MULT: float = 1.25
const PLAYER_FIRE_RATE_UPGRADE_MULT: float = 0.9  # lower = faster
const PLAYER_SHOT_SPEED_UPGRADE_MULT: float = 1.1

# Enemy Base Stats
const ENEMY_BASE_HEALTH: float = 30.0
const ENEMY_BASE_SPEED: float = 100.0
const ENEMY_BASE_DAMAGE: float = 5.0
const ENEMY_BASE_FIRE_RATE: float = 1.0
const ENEMY_BASE_SHOT_SPEED: float = 200.0

# Enemy Scaling per Wave (additive)
const ENEMY_HEALTH_SCALE_PER_WAVE: float = 8.0
const ENEMY_SPEED_SCALE_PER_WAVE: float = 5.0
const ENEMY_DAMAGE_SCALE_PER_WAVE: float = 1.0

# Wave Configuration
const WAVE_ENEMY_COUNT_BASE: int = 5
const WAVE_ENEMY_COUNT_SCALE: float = 1.5  # multiplicative per wave
const WAVE_SPAWN_INTERVAL: float = 1.5  # seconds between enemy spawns
const WAVE_PREP_TIME: float = 3.0  # seconds before wave starts
const WAVE_CLEAR_BONUS: float = 50.0  # score bonus for clearing wave

# Boss Configuration
const BOSS_HEALTH: float = 500.0
const BOSS_SPEED: float = 80.0
const BOSS_DAMAGE: float = 15.0
const BOSS_FIRE_RATE: float = 0.5
const BOSS_SHOT_SPEED: float = 250.0
const BOSS_SPAWN_TIME: float = 300.0  # 5 minutes into game
const BOSS_DEFEAT_BONUS: float = 500.0

# Pickup Configuration
const PICKUP_SPAWN_CHANCE: float = 0.3  # chance per enemy death
const PICKUP_TYPES: Array = ["health", "speed", "damage", "fire_rate", "shot_speed"]
const PICKUP_VALUE_BASE: float = 10.0
const PICKUP_LIFETIME: float = 10.0  # seconds before despawn

# Economy
const SCORE_PER_KILL: float = 10.0
const SCORE_PER_PICKUP: float = 5.0

# Difficulty Modifiers
const EASY_MULTIPLIER: float = 0.8
const NORMAL_MULTIPLIER: float = 1.0
const HARD_MULTIPLIER: float = 1.3
const INSANE_MULTIPLIER: float = 1.7