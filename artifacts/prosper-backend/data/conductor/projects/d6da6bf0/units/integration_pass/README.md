# Snake Micro v2

A compact single-file back-and-forth snake game. Steer a snake around a grid, eat food to grow, avoid walls and your own tail. Score display and game-over screen included.

## Setup

### Requirements
- Python 3.8+
- Standard library only (curses, sys, os, traceback)

### Installation
No external dependencies. Clone the repository and run:

```bash
python main.py
```

## Configuration

Environment variables (optional, overridden by defaults in code):

| Variable | Description | Default |
|----------|-------------|---------|
| `SNAKE_SPEED` | Milliseconds per tick (lower = faster) | `100` |
| `SNAKE_HIGH_SCORE_FILE` | Path to file storing high score | `~/.snake_high_score` |
| `SNAKE_GRID_ROWS` | Override grid height (otherwise auto from terminal) | auto |
| `SNAKE_GRID_COLS` | Override grid width (otherwise auto from terminal) | auto |

Example:

```bash
export SNAKE_SPEED=80
python main.py
```

## Gameplay

- **Arrow keys** or **WASD** to steer.
- **Q** to quit.
- Eat `*` to grow and increase score.
- Colliding with wall or self ends the game.

## Deployment

This is a terminal application; no server deployment required. For remote use, run via SSH or a web terminal (e.g., ttyd).

## Architecture

- `core_gameplay`: Game logic, movement, collision, scoring.
- `ui_system`: HUD, game-over screen rendering.
- `design_subagent`: Color palette and typography.
- `main.py`: Integration, entry point, input handling.

## Security

- No network endpoints; no authentication needed.
- All input is keyboard-only, validated for direction keys.
- No SQL, no secrets, no file writes beyond optional high-score persistence (sanitized).
- OWASP Top 10 mitigations applied: input validation, safe error handling, no hardcoded secrets.