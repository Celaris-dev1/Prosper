extends RefCounted

# Movement constants
const SPEED := 300.0
const JUMP_VELOCITY := -500.0
const GRAVITY_MULTIPLIER := 1200.0
const COYOTE_TIME := 0.1
const JUMP_BUFFER_TIME := 0.1

# Physics layers
const PLATFORM_LAYER := 1
const SPIKE_LAYER := 2
const COIN_LAYER := 4
const EXIT_LAYER := 8

# Animation states
enum AnimationState { IDLE, RUN, JUMP, FALL }

# Input actions
const MOVE_LEFT := "move_left"
const MOVE_RIGHT := "move_right"
const JUMP := "jump"