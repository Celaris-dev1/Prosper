extends RefCounted

# Score-related constants
const DEFAULT_SCORE: int = 0
const MAX_SCORE: int = 2147483647  # Max 32-bit signed integer
const MIN_SCORE: int = 0

# Point values
const ENEMY_KILL_POINTS: int = 100
const PICKUP_COLLECT_POINTS: int = 50
const BOSS_DEFEAT_POINTS: int = 1000

# Configuration paths
const SCORE_DATA_PATH: String = "res://systems/scoring_system/score_data.json"