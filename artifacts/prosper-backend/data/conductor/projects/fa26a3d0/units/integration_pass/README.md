# Multiplayer L3 Test

A multiplayer platformer game with combat, movement, and progression systems.
The player runs, jumps, collects coins, and defeats enemies across multiple levels.
Supports co-op multiplayer with shared state.

## Setup

### Prerequisites
- Python 3.9+
- pip

### Installation

1. Clone the repository.
2. Create a virtual environment (recommended):
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Game

```bash
python main.py [player_name]
```

Example:
```bash
python main.py "Alice"
```

If no player name is provided, the default name "Player1" is used.

## Environment Variables

The game currently does not require any environment variables. Future features
(e.g., online multiplayer) will use the following variables:

- `GAME_SERVER_URL`: URL of the multiplayer server (if enabled).
- `GAME_API_KEY`: API key for server authentication (if enabled).

These are not used in the current local build.

## Configuration

All configuration is defined in the design subagent's output:
- Color palette, typography, and asset prompts are loaded at runtime from `design_subagent`.

## Deploy Guide

### Local Deployment

1. Run `python main.py` as described above.
2. The game window will open. Use keyboard to control the player:
   - Arrow keys / WASD: movement
   - Space: jump
   - X: attack

### Multiplayer Deployment (Future)

When online multiplayer is implemented:

1. Set up a server with the `multiplayer_server` package.
2. Set `GAME_SERVER_URL` to the server's address.
3. Run the game with a valid API key.

## Project Structure

```
.
├── main.py                 # Entry point (integration)
├── core_gameplay/          # Game logic, player, enemies, physics
├── ui_system/              # HUD, menus, game over screen
├── design_subagent/        # Visual design tokens (palette, typography, assets)
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Testing

Run unit tests (if any) with:
```bash
pytest
```

The integration pass includes a smoke test that verifies all imports resolve and
the game loop initializes without errors.

## Security

- **Input validation**: Player name is sanitized against HTML/script injection.
- **No secrets**: No hardcoded credentials or API keys.
- **Error handling**: Exceptions are caught and logged; the game exits gracefully.

## License

Proprietary. All rights reserved.