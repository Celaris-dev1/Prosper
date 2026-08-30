extends RefCounted

# Player movement and input constants
const ACCELERATION: float = 1200.0
const DECELERATION: float = 800.0
const MAX_SPEED: float = 400.0
const ROTATION_SPEED: float = 5.0
const DEAD_ZONE: float = 0.1
const SCREEN_MARGIN: float = 50.0

# Input action names
const INPUT_MOVE_UP: String = "move_up"
const INPUT_MOVE_DOWN: String = "move_down"
const INPUT_MOVE_LEFT: String = "move_left"
const INPUT_MOVE_RIGHT: String = "move_right"
const INPUT_PAUSE: String = "pause"