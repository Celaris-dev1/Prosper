# Neon Platformer v3 - Integration Guide

## Overview
This project integrates four core systems:
- **Design Subagent** – theme, palette, HUD layout, asset prompts.
- **Player Controller** – run, jump, double-jump, wall-slide, coyote time, animation FSM.
- **Level System** – tilemap loading, collision layers, camera bounds, checkpoints, transitions.
- **Enemy AI** – patrol, aggro, attack patterns, pooled enemies, boss variants.

## Setup

### Prerequisites
- Python 3.9+
- Pygame (or equivalent) for rendering – adjust imports in `design_subagent` if needed.

### Installation
```bash
pip install -r requirements.txt
```

### Configuration
Environment variables (optional):
- `NEON_CONFIG` – path to a JSON config file.
- `NEON_LEVEL` – starting level number.
- `NEON_DEBUG` – set to `1` to enable verbose logging.

Example config (`config.json`):
```json
{
  "design": { "theme": "neon", "palette": "synthwave" },
  "player": { "speed": 250, "jump_force": 420 },
  "level": { "start": 1, "tilemap": "levels/level1.json" },
  "enemy": { "pool_size": 30, "aggro_radius": 180 }
}
```

## Running the Game
```bash
python main.py
```

## Deployment
- **Local**: Run the script directly.
- **Server**: If using a headless environment, disable rendering in `DesignSystem` (set `headless=True`).
- **Web (experimental)**: Use Pygbag to compile to WebAssembly if needed.

## Security Notes
- No external network calls; all input is local and validated.
- No hardcoded secrets – configuration is externalized.
- Input handling sanitizes keyboard events to prevent injection.

## Integration Tests
Run `pytest tests/` to verify:
- All systems load without import errors.
- Player–enemy collision events fire correctly.
- Level transitions reset player and enemies as expected.
- Design system renders without exceptions.