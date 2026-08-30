# Roguelike Dungeon v2 - Integration

This is the integration pass that wires together all subsystems:
- `design_subagent` – color palette and HUD theming
- `player_controller` – player movement and input
- `combat_system` – weapon firing and projectile physics
- `enemy_ai` – enemy behavior and pathfinding

## Setup

1. Ensure all subsystem modules are in the same directory or on `PYTHONPATH`.
2. Install Python 3.8+ (no external dependencies required).
3. Run the game:
   ```bash
   python main.py
   ```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `PLAYER_X` | Starting x position | `100` |
| `PLAYER_Y` | Starting y position | `100` |
| `PLAYER_SPEED` | Player movement speed | `200` |
| `PROJECTILE_SPEED` | Projectile travel speed | `400` |
| `DIFFICULTY` | `easy`, `normal`, or `hard` | `normal` |
| `THEME` | Color theme (`dark`, `light`, etc.) | `dark` |

All numeric variables are validated; invalid values cause a clean exit.

## Deploy

This is a client-side integration (no network endpoints). For production:
- Package as a single executable using PyInstaller.
- Set environment variables in the deployment environment.
- Run `main.py` in the target environment.

## Security

- No network endpoints, so no authentication or rate limiting needed.
- All input from environment variables is validated to prevent malformed config.
- No hardcoded secrets; sensitive data should be provided via environment variables.
- No SQL usage; all logic is in-memory.

## Testing

Manual smoke test: run `main.py` and verify the player position updates. No automated tests are included in this integration unit.