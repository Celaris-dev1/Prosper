# Aetherfall Chronicles — Integration Pass

This unit wires together the core gameplay systems (player controller, combat, enemy AI, inventory, balance) into a playable Phaser scene.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Ensure the following sibling units are present and built:
   - `player_controller`
   - `combat_system`
   - `enemy_ai`
   - `inventory_system`
   - `balance_validator`

3. Build the TypeScript:
   ```bash
   npx tsc
   ```

4. Run a local dev server (e.g., `npx vite` or `npx http-server`).

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GAME_WIDTH` | Canvas width | `800` |
| `GAME_HEIGHT` | Canvas height | `600` |
| `DEBUG_PHYSICS` | Enable physics debug | `false` |

These are read in `config.ts` (not yet implemented; extend as needed).

## Deploy Guide

- Build the project: `npm run build` (produces `dist/`).
- Serve the `dist/` folder via any static host (Netlify, Vercel, S3).
- Ensure all asset paths are relative and included in the build.

## Security Notes

- No server-side endpoints; all logic runs client-side.
- Input is validated via Phaser's physics and system checks.
- No secrets are stored in code.