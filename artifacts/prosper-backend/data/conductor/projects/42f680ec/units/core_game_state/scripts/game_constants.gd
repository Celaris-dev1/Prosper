extends RefCounted

# Game constants for Stormveil Keep
class_name GameConstants

# Wave settings
const WAVE_START_DELAY: float = 3.0
const WAVE_BETWEEN_DELAY: float = 5.0
const WAVE_SPAWN_INTERVAL: float = 1.5

# Initial game values
const INITIAL_HEALTH: int = 100
const INITIAL_SUPPLIES: int = 50
const INITIAL_SCORE: int = 0
const INITIAL_WAVE: int = 1

# Game limits
const MAX_HEALTH: int = 100
const MAX_SUPPLIES: int = 100
const MIN_HEALTH: int = 0
const MIN_SUPPLIES: int = 0

# Supply costs
const REPAIR_COST: int = 5
const AMMO_COST: int = 2

# Save system
const SAVE_SLOT: String = "user://savegame.dat"
const SAVE_VERSION: int = 1

# State names
enum GameState { START, GAMEPLAY, GAME_OVER }