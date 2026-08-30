extends RefCounted

# Enemy constants for Godot Ep Synth V2
# Centralized configuration for enemy types, speeds, health, etc.

# Enemy types
enum EnemyType { BASIC, FAST, TANK, BOSS }

# Movement speeds (pixels per second)
const SPEED_BASIC := 150.0
const SPEED_FAST := 250.0
const SPEED_TANK := 100.0
const SPEED_BOSS := 120.0

# Health values
const HEALTH_BASIC := 30
const HEALTH_FAST := 20
const HEALTH_TANK := 60
const HEALTH_BOSS := 500

# Damage values
const DAMAGE_BASIC := 10
const DAMAGE_FAST := 5
const DAMAGE_TANK := 20
const DAMAGE_BOSS := 40

# Score values
const SCORE_BASIC := 100
const SCORE_FAST := 150
const SCORE_TANK := 200
const SCORE_BOSS := 1000

# Spawn distances from player (pixels)
const SPAWN_DISTANCE_MIN := 200.0
const SPAWN_DISTANCE_MAX := 400.0

# Screen bounds padding
const SCREEN_PADDING := 50.0

# AI behavior weights
const CHASE_WEIGHT := 0.7
const AVOID_WEIGHT := 0.3
const FLEE_HEALTH_THRESHOLD := 0.3  # Flee when health below 30%

# Collision layers
const ENEMY_LAYER := 1
const PLAYER_LAYER := 2
const PICKUP_LAYER := 4