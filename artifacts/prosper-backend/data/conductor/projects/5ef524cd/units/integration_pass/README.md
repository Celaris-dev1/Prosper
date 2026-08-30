# Space MMO - Integration Pass

This unit integrates all previously built systems into a cohesive client application using Godot 4.3 and GDScript.

## Setup

1. **Clone the repository** and ensure all dependent modules are present in their respective directories:
   - `auth/` (auth_server.gd)
   - `persistence/` (persistence_layer.gd)
   - `world/` (world_server.gd)
   - `matchmaking/` (matchmaking.gd)
   - `chat/` (chat_system.gd)
   - `player/` (player_controller.gd)
   - `combat/` (combat_system.gd)
   - `economy/` (economy_engine.gd)
   - `faction/` (faction_system.gd)
   - `economy_sim/` (economy_simulator.gd)

2. **Install Godot 4.3** (or later) from [godotengine.org](https://godotengine.org/).

3. **Open the project** in Godot:
   - Launch Godot and import the `project.godot` file.

4. **Set environment variables** (or create a `.env` file in the project root):
   - `SPACE_MMO_SERVER_URL` - Base URL of the game server (default: `http://localhost:8080`)
   - `SPACE_MMO_AUTH_TOKEN` - Optional authentication token for API requests
   - `SPACE_MMO_DB_HOST`, `SPACE_MMO_DB_PORT`, `SPACE_MMO_DB_USER`, `SPACE_MMO_DB_PASSWORD`, `SPACE_MMO_DB_NAME` - Database connection details (used by persistence layer)

5. **Run the project**:
   - Press F5 in the Godot editor or run `godot` from the command line.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SPACE_MMO_SERVER_URL` | Base URL for the game server API | `http://localhost:8080` |
| `SPACE_MMO_AUTH_TOKEN` | Bearer token for authenticated requests | empty |
| `SPACE_MMO_DB_HOST` | Database host | `localhost` |
| `SPACE_MMO_DB_PORT` | Database port | `5432` |
| `SPACE_MMO_DB_USER` | Database user | `postgres` |
| `SPACE_MMO_DB_PASSWORD` | Database password | empty |
| `SPACE_MMO_DB_NAME` | Database name | `space_mmo` |

## Deploy Guide

### Client Deployment

1. **Build the client**:
   - In Godot, go to **Project > Export** and configure a target platform (e.g., Windows, Linux, macOS, Web).
   - Ensure all dependencies are included in the export.

2. **Set environment variables** on the target machine or provide a `.env` file.

3. **Run the executable** or serve the web build.

### Server Deployment

The server components (auth, persistence, world, etc.) are deployed separately. Ensure the `SPACE_MMO_SERVER_URL` points to the correct server endpoint.

## Testing

Run the integration tests from the command line:

```bash
godot --script tests/test_integration.gd
```

This verifies that all modules load, config loads, and network requests work.

## Security

- All API requests include an `Authorization` header when a token is set.
- Input validation is performed in the network manager and integration manager.
- No hardcoded secrets; all configuration comes from environment variables.
- Rate limiting is applied client-side to prevent abuse.
- SQL injection is avoided by using parameterized queries in the persistence layer (server-side).