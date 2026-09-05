# Serpent Garden - Classic Snake

Grid-based classic snake game on a 20x20 tile board. Player steers an ever-growing snake with arrow keys or WASD to eat apples that spawn at random empty cells. Each apple eaten grows the snake by one.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build the project:
   ```bash
   npm run build
   ```

3. Start the development server:
   ```bash
   npm start
   ```

## Environment Variables

No environment variables are required for local development. For deployment, ensure the static build output is served from the `dist/` directory.

## Deploy Guide

### Static Hosting (e.g., Netlify, Vercel, GitHub Pages)

1. Build the project:
   ```bash
   npm run build
   ```
2. Deploy the `dist/` directory to your static host.

### Docker

A `Dockerfile` is not included in this unit; refer to the project-level deployment configuration.

## Controls

- Arrow keys or WASD to change direction.
- The snake cannot reverse direction instantly.

## Architecture

This integration pass wires together the following units:

- `core_gameplay` – game state, snake movement, apple spawning, collision detection.
- `ui_system` – score display, game over overlay.
- `asset_manifest` – constants for tile size, grid size, and asset keys.
- `design_subagent` – color palette and visual design constants.

The entry point is `main.ts`, which creates a Phaser game with the configuration in `config.ts`. The `GameScene` handles input, updates the game state, and renders the snake and apple using graphics primitives.