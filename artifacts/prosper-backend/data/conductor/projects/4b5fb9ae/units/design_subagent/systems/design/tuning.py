"""
Tuning constants for Flappy Orbit.
Single source of truth for gameplay parameters.
"""

TUNING = {
    # Physics
    "gravity": 0.35,               # downward acceleration (pixels/frame^2)
    "thrust": -6.5,                # upward impulse on tap (pixels/frame)
    "max_fall_speed": 8.0,         # terminal velocity
    "rotation_speed": 0.12,        # radians per frame toward velocity direction

    # Asteroid generation
    "asteroid_spawn_interval": 1.8,  # seconds between asteroid pairs
    "asteroid_gap_min": 120,         # minimum vertical gap (pixels)
    "asteroid_gap_max": 180,         # maximum vertical gap (pixels)
    "asteroid_speed": 2.5,           # horizontal speed (pixels/frame)
    "asteroid_width": 60,            # asteroid sprite width (pixels)
    "asteroid_height": 240,          # asteroid sprite height (pixels)

    # Scoring
    "score_per_gap": 1,              # points per asteroid pair passed

    # Difficulty scaling
    "difficulty_ramp": 0.02,         # per-second increase in asteroid speed
    "difficulty_ramp_interval": 10,  # seconds between speed increments
    "max_asteroid_speed": 6.0,       # cap on asteroid speed

    # Screen / world
    "screen_width": 480,
    "screen_height": 720,
    "ground_height": 80,

    # Player
    "player_radius": 18,             # collision radius (pixels)
    "player_start_x": 120,
    "player_start_y": 360,

    # Game states
    "state_ready": "ready",
    "state_playing": "playing",
    "state_gameover": "gameover",
}

def validate_tuning(tuning=None):
    """Validate tuning values are within sane ranges."""
    t = tuning or TUNING
    errors = []
    if t["gravity"] <= 0:
        errors.append("gravity must be positive")
    if t["thrust"] >= 0:
        errors.append("thrust must be negative (upward impulse)")
    if t["max_fall_speed"] <= 0:
        errors.append("max_fall_speed must be positive")
    if t["asteroid_speed"] <= 0:
        errors.append("asteroid_speed must be positive")
    if t["score_per_gap"] <= 0:
        errors.append("score_per_gap must be positive")
    if t["difficulty_ramp"] < 0:
        errors.append("difficulty_ramp cannot be negative")
    if t["max_asteroid_speed"] < t["asteroid_speed"]:
        errors.append("max_asteroid_speed must be >= asteroid_speed")
    return errors