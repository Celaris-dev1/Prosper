extends RefCounted

# Movement constants
const SPEED := 300.0
const ROTATION_SPEED := 5.0
const ACCELERATION := 12.0
const FRICTION := 10.0
const SCREEN_MARGIN := 50.0

# Input action names
const ACTION_MOVE_UP := "move_up"
const ACTION_MOVE_DOWN := "move_down"
const ACTION_MOVE_LEFT := "move_left"
const ACTION_MOVE_RIGHT := "move_right"

# Physics
const MIN_DELTA := 0.001