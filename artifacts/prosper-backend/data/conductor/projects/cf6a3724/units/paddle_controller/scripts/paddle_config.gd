extends RefCounted

# Paddle configuration constants
const DEFAULT_WIDTH: float = 150.0
const DEFAULT_HEIGHT: float = 20.0
const DEFAULT_SPEED: float = 600.0
const DEFAULT_COLOR: Color = Color(1.0, 1.0, 1.0)  # White
const MIN_WIDTH: float = 50.0
const MAX_WIDTH: float = 300.0

# Input action names
const ACTION_MOVE_LEFT: String = "paddle_left"
const ACTION_MOVE_RIGHT: String = "paddle_right"

# Screen boundaries (set dynamically in _ready)
var screen_width: float = 0.0
var screen_height: float = 0.0

# Current paddle width (can be modified by power-ups)
var current_width: float = DEFAULT_WIDTH

func _init() -> void:
	pass