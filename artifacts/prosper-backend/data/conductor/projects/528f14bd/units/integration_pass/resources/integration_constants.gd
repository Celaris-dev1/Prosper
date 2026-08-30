extends Resource

## IntegrationConstants - Centralized constants for integration testing
## Used across all integration test scenarios

@export var SCENE_TRANSITION_TIMEOUT: float = 2.0
@export var COLLISION_VALIDATION_THRESHOLD: float = 0.1
@export var STATE_CHANGE_DELAY: float = 0.5

@export var VALID_SCENES: Array[String] = [
	"res://scenes/main_menu.tscn",
	"res://scenes/level_1.tscn",
	"res://scenes/hud.tscn",
	"res://scenes/game_over.tscn"
]

@export var VALID_STATES: Array[String] = [
	"menu",
	"playing",
	"paused",
	"level_complete",
	"game_over"
]

@export var COLLISION_TYPES: Array[String] = [
	"ball_paddle",
	"ball_brick",
	"ball_wall",
	"paddle_wall"
]

func is_valid_scene(scene_path: String) -> bool:
	return scene_path in VALID_SCENES

func is_valid_state(state: String) -> bool:
	return state in VALID_STATES

func is_valid_collision_type(collision_type: String) -> bool:
	return collision_type in COLLISION_TYPES