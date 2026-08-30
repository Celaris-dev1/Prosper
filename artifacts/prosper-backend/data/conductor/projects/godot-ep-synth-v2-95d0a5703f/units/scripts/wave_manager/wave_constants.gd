extends RefCounted
class_name WaveConstants

# Wave Manager Constants
# Centralized configuration for wave system

# Wave timing
const DEFAULT_WAVE_DELAY: float = 3.0
const MIN_WAVE_DELAY: float = 0.5
const MAX_WAVE_DELAY: float = 30.0

# Enemy counts
const MIN_ENEMIES_PER_WAVE: int = 1
const MAX_ENEMIES_PER_WAVE: int = 50

# Difficulty scaling
const DIFFICULTY_INCREMENT: float = 0.15
const BASE_DIFFICULTY: float = 1.0

# Boss fight
const BOSS_FIGHT_DURATION: float = 60.0
const BOSS_COOLDOWN: float = 10.0

# Error codes
const ERR_INVALID_WAVE_DATA: int = 1
const ERR_NEGATIVE_DELAY: int = 2
const ERR_ZERO_ENEMIES: int = 3
const ERR_INVALID_ENEMY_TYPE: int = 4