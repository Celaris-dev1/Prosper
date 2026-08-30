extends RefCounted

# Movement and boundary constants for the player ship
const SPEED := 300.0
const ROTATION_SPEED := 5.0
const ACCELERATION := 1200.0
const FRICTION := 1000.0
const SCREEN_MARGIN := 50.0

# Input action names
const ACTION_MOVE_FORWARD := "move_forward"
const ACTION_MOVE_BACKWARD := "move_backward"
const ACTION_ROTATE_LEFT := "rotate_left"
const ACTION_ROTATE_RIGHT := "rotate_right"

# Input validation thresholds
const INPUT_DEADZONE := 0.1
const MAX_DELTA := 1.0