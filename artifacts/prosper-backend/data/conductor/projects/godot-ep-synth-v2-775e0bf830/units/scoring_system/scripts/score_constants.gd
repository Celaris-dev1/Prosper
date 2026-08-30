extends RefCounted

# Score constants for the game
const BASE_ENEMY_SCORE: int = 100
const BASE_PICKUP_SCORE: int = 50
const BASE_BOSS_SCORE: int = 5000
const COMBO_THRESHOLD_SECONDS: float = 2.0
const MAX_COMBO_MULTIPLIER: int = 4
const SCORE_OVERFLOW_LIMIT: int = 2147483647  # Max 32-bit signed int
const MIN_SCORE: int = 0

# Multiplier steps (combo level -> multiplier)
const COMBO_MULTIPLIERS: Array = [1, 2, 3, 4]