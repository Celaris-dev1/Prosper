# Neon Platformer v2

A polished side-scrolling platformer built with Python and Pygame.

## Setup

1. Install Python 3.10+ and pip.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the game:
   ```bash
   python main.py
   ```

## Environment Variables

No environment variables are required. All configuration is internal.

## Controls

- **Arrow keys** – move left/right
- **Space** – jump (double jump supported)
- **Escape** – quit

## Deployment

This is a desktop application. To build an executable, use PyInstaller:
```bash
pyinstaller --onefile --windowed main.py
```

## Architecture

- `main.py` – entry point
- `game/integration.py` – orchestrates subsystems
- `design_subagent`, `player_controller`, `level_system`, `enemy_ai` – core systems

All subsystems are imported and wired together in `game/integration.py`.