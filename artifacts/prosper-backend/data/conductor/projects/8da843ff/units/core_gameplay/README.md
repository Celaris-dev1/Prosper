# Core Gameplay

This unit implements the primary game loop, player input, and main mechanic for an arcade game. The player controls a probe on a grid, collecting items while avoiding obstacles. The game ends when all items are collected (win) or when the probe hits an obstacle or time runs out (lose).

## Modules

- `core_gameplay/models.py` – Data models for game state, player, collectibles, obstacles, and enums.
- `core_gameplay/services.py` – `GameEngine` class that manages game lifecycle, input handling, and updates.
- `core_gameplay/__init__.py` – Public API re-exports.

## Usage

```python
from core_gameplay import GameEngine, Direction

engine = GameEngine(width=10, height=10, time_limit=60)
state = engine.start(player_start=(0, 0))
engine.handle_input(Direction.RIGHT)
engine.update(1.0)
print(engine.get_state())
```

## Tests

Run with `pytest tests/`.