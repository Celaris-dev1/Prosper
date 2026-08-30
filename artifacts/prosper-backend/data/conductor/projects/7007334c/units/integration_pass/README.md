# Neon Platformer

A small polished side-scrolling platformer with a player character that runs and jumps across a scrolling level collecting gems and reaching a flag, with enemies to avoid, simple physics, and parallax backgrounds.

## Setup

### Prerequisites
- Python 3.8+
- [pygame](https://www.pygame.org/wiki/GettingStarted) (install via `pip install pygame`)

### Installation
1. Clone the repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   (If no `requirements.txt` exists, install `pygame` manually.)
3. Ensure the following subsystems are present in the same directory:
   - `player_controller.py`
   - `level_system.py`
   - `enemy_ai.py`
   - `design_subagent.py`

### Running the Game
```bash
python main.py
```

### Configuration (Environment Variables)
| Variable       | Default          | Description                          |
|----------------|------------------|--------------------------------------|
| `SCREEN_WIDTH` | `800`            | Window width in pixels               |
| `SCREEN_HEIGHT`| `600`            | Window height in pixels              |
| `FPS`          | `60`             | Frames per second                    |
| `LEVEL_FILE`   | `levels/level1.json` | Path to level tilemap data       |

Example:
```bash
SCREEN_WIDTH=1024 SCREEN_HEIGHT=768 FPS=60 LEVEL_FILE=levels/custom.json python main.py
```

## Controls
- **Arrow Keys** or **WASD**: Move / Jump (implementation depends on `PlayerController`)
- **Enter** / **Space**: Start game, return to menu after game over

## Deployment
This is a local desktop game; no server deployment is required. To distribute:
1. Package with PyInstaller or similar:
   ```bash
   pip install pyinstaller
   pyinstaller --onefile --windowed main.py
   ```
2. Include the `levels/` directory and any asset files.

## Architecture
- `main.py` – Integration entry point, game loop, state management.
- `player_controller.py` – Handles player physics and input.
- `level_system.py` – Tilemap loading, collision, and camera bounds.
- `enemy_ai.py` – Patrol, aggro, and attack patterns.
- `design_subagent.py` – Provides sprites, backgrounds, and audio.

## Security
No network endpoints are used. All input is validated via environment variable parsers. No secrets are hardcoded.

## Tests
Run the integration smoke test (if provided) to verify all subsystems instantiate correctly:
```bash
python -m unittest tests.test_integration
```
(Test file not included in this unit; refer to project test suite.)