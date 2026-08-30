extends RefCounted

## Validation Constants for Design Subagent
## Centralized thresholds, patterns, and rules for game design validation.

# Validation thresholds
const MAX_VALIDATION_ERRORS := 10
const MAX_CIRCULAR_DEPENDENCY_DEPTH := 5
const MAX_SCENE_DEPENDENCY_DEPTH := 10

# Scene key patterns (regex strings for validation)
const SCENE_KEY_PATTERN := "^[a-z][a-z0-9_]*$"
const SCENE_KEY_MAX_LENGTH := 64

# Allowed scene key prefixes (must match frontend requirements)
const ALLOWED_SCENE_PREFIXES := [
	"combat_",
	"galaxy_",
	"ui_",
	"ship_",
	"enemy_",
	"pickup_",
	"boss_",
	"effect_",
	"audio_"
]

# Required scene keys (must exist in the project)
const REQUIRED_SCENE_KEYS := [
	"combat_hud",
	"galaxy_map",
	"ship_player",
	"enemy_basic",
	"pickup_health",
	"pickup_upgrade",
	"boss_final",
	"ui_main_menu",
	"ui_pause_menu",
	"ui_game_over"
]

# Forbidden circular dependency pairs (known problematic cycles)
const FORBIDDEN_CIRCULAR_PAIRS := [
	["combat_hud", "galaxy_map"],
	["ship_player", "enemy_basic"],
	["ui_main_menu", "ui_pause_menu"]
]

# Dependency types
enum DependencyType {
	SCENE,
	SCRIPT,
	RESOURCE,
	SIGNAL
}

# Validation error codes
enum ValidationErrorCode {
	ERR_MISSING_SCENE,
	ERR_INVALID_SCENE_KEY,
	ERR_CIRCULAR_DEPENDENCY,
	ERR_MISSING_DEPENDENCY,
	ERR_PRIORITY_CONFLICT,
	ERR_DUPLICATE_SCENE_KEY
}

# Priority levels for systems
enum SystemPriority {
	LOW,
	MEDIUM,
	HIGH,
	CRITICAL
}