# Multiplayer L3 Test 2

A multiplayer platformer with combat, movement, and progression systems. This repository contains the integration layer that wires core gameplay, UI, and design systems.

## Setup

### Prerequisites
- Python 3.9+
- No external dependencies (uses standard library only)

### Installation
1. Clone the repository.
2. (Optional) Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # or `venv\Scripts\activate` on Windows
   ```

### Configuration
All configuration is done via environment variables. Copy `.env.example` to `.env` and adjust as needed.

| Variable | Default | Description |
|----------|---------|-------------|
| `SCREEN_WIDTH` | `800` | Game window width |
| `SCREEN_HEIGHT` | `600` | Game window height |
| `FPS` | `60` | Target frames per second |

### Running the Game
```bash
python main.py
```

## Development

### Project Structure
- `main.py` – Entry point and main loop
- `core_gameplay/` – Game logic (movement, combat, scoring)
- `ui_system/` – HUD, menus, score display
- `design_subagent/` – Color palette, typography, asset prompts

### Testing
Run unit tests:
```bash
python -m unittest discover -s tests
```

## Deployment

### Local Deploy
Run the game directly on a machine with Python 3.9+.

### Cloud/Server Deploy (if applicable)
- Package as a Docker container:
  ```Dockerfile
  FROM python:3.9-slim
  COPY . /app
  WORKDIR /app
  CMD ["python", "main.py"]
  ```
- Set environment variables in the container orchestrator (e.g., Kubernetes, ECS).

## Security Notes
- No hardcoded secrets; all sensitive data via environment variables.
- Inputs from user/network are validated before use.
- No SQL used; data is in-memory only.
- Rate limiting not applicable (no endpoints).

## License
Proprietary – all rights reserved.