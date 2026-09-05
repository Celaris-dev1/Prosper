# Void Patrol Space Shooter

Vertical scrolling space shooter built with Phaser 3 and TypeScript.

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

The game does not require any environment variables for local development. For deployment, set the following if needed:

- `GAME_WIDTH` – override canvas width (default: 800)
- `GAME_HEIGHT` – override canvas height (default: 600)

These are read in `src/config.ts` if present.

## Deploy Guide

1. Build the project: `npm run build`
2. Deploy the `dist/` folder to any static host (e.g., Netlify, Vercel, GitHub Pages).
3. Ensure the server serves `index.html` as the entry point.

## Architecture

- `src/main.ts` – entry point, creates Phaser game.
- `src/config.ts` – game configuration.
- `src/scenes/GameScene.ts` – main scene, wires player, enemies, combat, and balance systems.
- Systems are imported from sibling units:
  - `player_controller` – player movement and shooting.
  - `combat_system` – bullet/enemy collisions and scoring.
  - `enemy_ai` – enemy spawning and movement.
  - `balance_validator` – runtime balance checks.
  - `asset_manifest` – asset keys and URLs.
  - `design_subagent` – design constants.

## Controls

- Arrow keys: move left/right
- Space: fire bullets