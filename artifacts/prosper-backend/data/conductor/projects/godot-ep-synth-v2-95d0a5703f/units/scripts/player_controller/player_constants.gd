extends RefCounted
class_name PlayerConstants

# Player movement and physics constants
const ACCELERATION: float = 300.0
const DECELERATION: float = 200.0
const MAX_SPEED: float = 200.0
const ROTATION_SPEED: float = 5.0
const SHOOT_COOLDOWN: float = 0.2

# Input action names
const ACTION_MOVE_UP: String = "move_up"
const ACTION_MOVE_DOWN: String = "move_down"
const ACTION_MOVE_LEFT: String = "move_left"
const ACTION_MOVE_RIGHT: String = "move_right"
const ACTION_SHOOT: String = "shoot"

# Screen clamp margins (pixels from edge)
const SCREEN_MARGIN: float = 20.0