extends RefCounted

# Physics constants for paddle and ball behavior
const PADDLE_WIDTH: float = 100.0
const PADDLE_HEIGHT: float = 20.0
const PADDLE_SPEED: float = 600.0
const BALL_RADIUS: float = 10.0
const BALL_SPEED: float = 400.0
const SCREEN_WIDTH: float = 800.0
const SCREEN_HEIGHT: float = 600.0
const PADDLE_MARGIN: float = 20.0
const MAX_BOUNCE_ANGLE: float = PI / 3  # 60 degrees max deflection