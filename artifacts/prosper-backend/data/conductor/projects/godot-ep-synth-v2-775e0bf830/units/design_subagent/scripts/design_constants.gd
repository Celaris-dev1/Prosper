extends RefCounted
## Design Constants for Godot Ep Synth V2
## Centralized configuration for all design validation checks

# Player constants
const PLAYER_BASE_HEALTH: int = 100
const PLAYER_BASE_SPEED: float = 200.0
const PLAYER_BASE_DAMAGE: int = 10
const PLAYER_BASE_FIRE_RATE: float = 0.2  # seconds between shots

# Wave constants
const WAVE_BASE_ENEMIES: int = 5
const WAVE_ENEMY_INCREMENT: int = 2
const WAVE_DIFFICULTY_MULTIPLIER: float = 1.15
const WAVE_SPAWN_INTERVAL: float = 1.5  # seconds
const WAVE_MAX_CONCURRENT_ENEMIES: int = 20

# Enemy constants
const ENEMY_BASE_HEALTH: int = 30
const ENEMY_BASE_SPEED: float = 100.0
const ENEMY_BASE_DAMAGE: int = 5
const ENEMY_SPAWN_DISTANCE: float = 500.0  # pixels from player

# Pickup constants
const PICKUP_SPAWN_CHANCE: float = 0.3  # 30% chance per enemy death
const PICKUP_DURATION: float = 10.0  # seconds before despawn
const PICKUP_TYPES: Array = ["health", "damage", "fire_rate", "speed"]

# Boss constants
const BOSS_HEALTH: int = 500
const BOSS_DAMAGE: int = 20
const BOSS_SPAWN_TIME: float = 60.0  # seconds into the game
const BOSS_ATTACK_INTERVAL: float = 2.0  # seconds

# Scene references (must match actual scene paths)
const PLAYER_SCENE: String = "res://scenes/player.tscn"
const ENEMY_SCENE: String = "res://scenes/enemy.tscn"
const PICKUP_SCENE: String = "res://scenes/pickup.tscn"
const BOSS_SCENE: String = "res://scenes/boss.tscn"
const MAIN_SCENE: String = "res://scenes/main.tscn"

# Progression constants
const UPGRADE_COST_MULTIPLIER: float = 1.5
const SCORE_PER_ENEMY: int = 100
const SCORE_PER_BOSS: int = 1000

# Validation thresholds
const MAX_ALLOWED_DIFFICULTY_VARIANCE: float = 0.2  # 20% variance allowed
const MIN_ENEMY_SPAWN_DISTANCE: float = 300.0
const MAX_ENEMY_SPAWN_DISTANCE: float = 700.0
const MIN_WAVE_DURATION: float = 10.0  # seconds
const MAX_WAVE_DURATION: float = 120.0  # seconds

func get_constants_dict() -> Dictionary:
	return {
		"player": {
			"base_health": PLAYER_BASE_HEALTH,
			"base_speed": PLAYER_BASE_SPEED,
			"base_damage": PLAYER_BASE_DAMAGE,
			"base_fire_rate": PLAYER_BASE_FIRE_RATE
		},
		"wave": {
			"base_enemies": WAVE_BASE_ENEMIES,
			"enemy_increment": WAVE_ENEMY_INCREMENT,
			"difficulty_multiplier": WAVE_DIFFICULTY_MULTIPLIER,
			"spawn_interval": WAVE_SPAWN_INTERVAL,
			"max_concurrent": WAVE_MAX_CONCURRENT_ENEMIES
		},
		"enemy": {
			"base_health": ENEMY_BASE_HEALTH,
			"base_speed": ENEMY_BASE_SPEED,
			"base_damage": ENEMY_BASE_DAMAGE,
			"spawn_distance": ENEMY_SPAWN_DISTANCE
		},
		"pickup": {
			"spawn_chance": PICKUP_SPAWN_CHANCE,
			"duration": PICKUP_DURATION,
			"types": PICKUP_TYPES
		},
		"boss": {
			"health": BOSS_HEALTH,
			"damage": BOSS_DAMAGE,
			"spawn_time": BOSS_SPAWN_TIME,
			"attack_interval": BOSS_ATTACK_INTERVAL
		},
		"scenes": {
			"player": PLAYER_SCENE,
			"enemy": ENEMY_SCENE,
			"pickup": PICKUP_SCENE,
			"boss": BOSS_SCENE,
			"main": MAIN_SCENE
		},
		"progression": {
			"upgrade_cost_multiplier": UPGRADE_COST_MULTIPLIER,
			"score_per_enemy": SCORE_PER_ENEMY,
			"score_per_boss": SCORE_PER_BOSS
		}
	}