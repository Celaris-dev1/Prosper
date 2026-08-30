# Celaris Integration

This is the integration layer for the Celaris MMO. It wires together all subsystems (auth, persistence, world, matchmaking, chat, player controller, combat, economy, faction, economy simulator, and balance validator) into a single entry point.

## Setup

1. **Clone the repository** and ensure all subsystem modules are present in their expected directories:
   - `res://auth/auth_server.gd`
   - `res://persistence/persistence_layer.gd`
   - `res://world/world_server.gd`
   - `res://matchmaking/matchmaking.gd`
   - `res://chat/chat_system.gd`
   - `res://player/player_controller.gd`
   - `res://combat/combat_system.gd`
   - `res://economy/economy_engine.gd`
   - `res://faction/faction_system.gd`
   - `res://economy/economy_simulator.gd`
   - `res://balance/balance_validator.gd`

2. **Install Godot** (4.x recommended) and open the project root.

3. **Set environment variables** (see below).

4. **Run the project** – the main scene should be `main.gd` (or attach it to a root node). The integration will initialize all systems in order.

## Environment Variables

The following environment variables are required for production:

| Variable          | Description                                      | Example                          |
|-------------------|--------------------------------------------------|----------------------------------|
| `DATABASE_URL`    | Connection string for the persistence layer      | `postgresql://user:pass@localhost/db` |
| `JWT_SECRET`      | Secret used for signing auth tokens              | `change-me-in-production`        |
| `REDIS_URL`       | Optional – for caching/rate limiting             | `redis://localhost:6379`         |
| `WORLD_SERVER_PORT` | Port for the world server (default 8080)       | `8080`                           |
| `MATCHMAKING_URL` | URL of the matchmaking service                   | `http://localhost:8081`          |

All secrets must be provided via the environment. Never hardcode them in code.

## Deploy Guide

### Local Development
- Run `godot --path .` to start the game client.
- For headless server mode, use `godot --headless --path .` (ensure `main.gd` is the main loop).

### Production
- Build the project for the target platform (e.g., Linux server).
- Set all environment variables in the deployment environment (e.g., systemd, Docker, Kubernetes).
- Run the compiled binary. The integration will initialize all subsystems and begin accepting connections.

### Docker Example
```dockerfile
FROM godot:4.2
WORKDIR /app
COPY . .
ENV DATABASE_URL=postgresql://user:pass@db:5432/celaris
ENV JWT_SECRET=super-secret
CMD ["godot", "--headless", "--path", "/app"]
```

## Testing

Run the integration test with:
```bash
godot --script test_integration.gd
```
This verifies that all subsystems initialize without errors and that dependencies are correctly wired.