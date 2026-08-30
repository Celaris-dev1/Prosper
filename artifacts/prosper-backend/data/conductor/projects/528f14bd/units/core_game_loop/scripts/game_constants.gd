extends RefCounted

# Game state constants
enum GameState { START, PLAY, PAUSE, GAME_OVER, LEVEL_COMPLETE }

# Game configuration
const INITIAL_LIVES: int = 3
const BRICK_SCORE: int = 100
const LEVEL_TRANSITION_DELAY: float = 1.5

# Input actions
const ACTION_START: String = "ui_accept"
const ACTION_PAUSE: String = "ui_cancel"
const ACTION_MOVE_LEFT: String = "move_left"
const ACTION_MOVE_RIGHT: String = "move_right"