extends RefCounted

# Movement and boundary constants for the player ship
const SPEED := 300.0
const ROTATION_SPEED := 5.0
const ACCELERATION := 10.0
const DECELERATION := 8.0
const SCREEN_MARGIN := 50.0

# Input action names
const INPUT_MOVE_FORWARD := "move_forward"
const INPUT_MOVE_BACKWARD := "move_backward"
const INPUT_ROTATE_LEFT := "rotate_left"
const INPUT_ROTATE_RIGHT := "rotate_right"

# Screen dimensions (will be set at runtime)
var screen_width: float = 1920.0
var screen_height: float = 1080.0

func set_screen_dimensions(width: float, height: float) -> void:
	screen_width = width
	screen_height = height