extends RefCounted

# Scoring System Constants
# All score-related values are centralized here for easy tuning

# Base point values
const BASE_ENEMY_KILL_SCORE := 100
const BASE_PICKUP_SCORE := 50
const BASE_BOSS_DEFEAT_SCORE := 1000

# Combo multipliers
const COMBO_MULTIPLIER_START := 1.0
const COMBO_MULTIPLIER_MAX := 4.0
const COMBO_MULTIPLIER_INCREMENT := 0.1
const COMBO_TIMEOUT_SECONDS := 3.0

# Score validation limits
const MAX_SCORE := 999999999
const MIN_SCORE := 0

# High score defaults
const DEFAULT_HIGH_SCORES := [
	{"name": "AAA", "score": 5000},
	{"name": "BBB", "score": 3000},
	{"name": "CCC", "score": 1000},
	{"name": "DDD", "score": 500},
	{"name": "EEE", "score": 100}
]
const HIGH_SCORE_ENTRY_COUNT := 5