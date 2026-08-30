# Star Shield Omega Quality Gate — Integration Pass

This unit wires together all previously built systems into a playable Phaser 3 game. It provides the entry point, game scene orchestration, and build configuration.

## Prerequisites

- Node.js ≥ 16
- npm or yarn
- All dependency units must be built and available in the project root:
  - `player_controller/`
  - `combat_system/`
  - `enemy_ai/`
  - `balance_validator/`
  - `design_subagent/`
  - `asset_manifest/`

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build the project:
   ```bash
   npm run build
   ```

3. Start a local dev server (e.g., `npx http-server dist` or use Vite).

## Environment Variables

The game reads the following environment variables at build time (injected via `process.env`). They are optional and have sensible defaults.

| Variable | Default | Description |
|----------|---------|-------------|
| `GAME_WIDTH` | `800` | Canvas width in pixels |
| `GAME_HEIGHT` | `600` | Canvas height in pixels |
| `DEBUG_PHYSICS` | `false` | Enable Arcade Physics debug rendering |

Example `.env`:
```
GAME_WIDTH=1024
GAME_HEIGHT=768
DEBUG_PHYSICS=true
```

## Deploy Guide

1. Build the project: `npm run build`
2. Deploy the `dist/` folder to any static host (Netlify, Vercel, S3, etc.).
3. Ensure all assets referenced by `AssetManifest` are present in the deployed bundle.
4. No server-side components are required; the game runs entirely client-side.

## Verification

- Run `npm run build` and confirm no TypeScript errors.
- Open the built `index.html` (or serve the `dist` folder) and verify the game boots without console errors.
- Confirm that the player ship responds to input, enemies spawn, and shooting works.

## Security Notes

- No authentication or endpoints are used; all logic is client-side.
- User input is handled by Phaser's input system, which sanitizes keyboard events.
- No secrets are stored in the codebase.