# Phaser Maze Runner — Integration Pass

This unit wires together the core gameplay and UI systems into a single Phaser 3 game entry point.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Run the development server:
   ```bash
   npm run dev
   ```

3. Build for production:
   ```bash
   npm run build
   ```

## Environment Variables

The game is fully client-side; no environment variables are required. If you later add a backend, set `API_BASE_URL` for any network calls.

## Deploy Guide

1. Build the project:
   ```bash
   npm run build
   ```

2. Deploy the `dist/` folder to any static host (Netlify, Vercel, GitHub Pages, etc.).

3. Ensure the server serves `index.html` as the entry point and allows SPA fallback if needed.

## Project Structure

- `src/main.ts` — Phaser game bootstrap
- `src/config.ts` — Game configuration
- `src/scenes/GameScene.ts` — Main scene integrating maze, player, HUD, and win/lose logic

## Dependencies

This unit relies on the following already-built units:

- `core_gameplay` — Maze generation, player physics
- `ui_system` — HUD and game-over overlays
- `asset_manifest` — Texture and audio asset definitions (used via generated textures in this integration)
- `design_subagent` — Visual and level design guidelines

## Controls

- Arrow keys to move the player
- Collect the yellow key, then touch the red door to win
- Timer counts down from 30 seconds; reach 0 and you lose