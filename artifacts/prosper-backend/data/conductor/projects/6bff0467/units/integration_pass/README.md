# Star Striker — Integration Pass

This unit wires together the core gameplay, UI, score persistence, asset manifest, and design constants into a runnable Phaser game.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build the TypeScript:
   ```bash
   npm run build
   ```

3. Serve the `dist/` directory (or use a dev server). The game expects an HTML element with `id="game-container"`.

## Environment Variables

| Variable          | Description                                      | Default |
|-------------------|--------------------------------------------------|---------|
| `PHASER_DEBUG`    | Enable Phaser physics debug overlay              | `false` |
| `SCORE_API_URL`   | Endpoint for submitting/retrieving high scores   | (none)  |

Set these in a `.env` file or your deployment environment.

## Deploy Guide

- **Static hosting**: Build and upload the `dist/` folder to any static host (Netlify, Vercel, S3, etc.).
- **Container**: Use a simple Node/nginx image to serve the static files.
- **Environment**: Ensure `SCORE_API_URL` is set if score persistence is used.

## Project Structure

- `src/main.ts` — Phaser game configuration and entry point.
- `src/scenes/GameScene.ts` — Main gameplay scene integrating all systems.
- `package.json` — Dependencies and scripts.

## Dependencies

- `phaser` — Game engine.
- `core-gameplay` — Player, enemies, asteroids, bullets.
- `ui-system` — HUD and UI components.
- `score-persistence` — Score tracking and API integration.
- `asset-manifest` — Asset keys and paths.
- `design-subagent` — Design constants (screen size, spawn intervals, scores).