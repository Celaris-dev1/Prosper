# Depths of Avermore - Integration Pass

Top-down 2D action RPG dungeon crawler. This unit wires together the player controller, enemy AI, combat system, balance validator, and asset manifest into a playable Phaser scene.

## Prerequisites

- Node.js 18+
- npm 9+

## Installation

```bash
npm install
```

## Environment Variables

No environment variables are required for this client-side game.

## Build & Run

```bash
npm run build
npm start
```

For development with hot reload:

```bash
npm run dev
```

## Deploy Guide

1. Build the project: `npm run build`
2. Deploy the `dist/` folder to any static host (e.g., Netlify, Vercel, GitHub Pages).
3. Ensure all asset URLs in the asset manifest are relative or absolute and accessible.

## Dependencies

This unit depends on the following already-built units:

- `player_controller` — exports `PlayerController`
- `enemy_ai` — exports `EnemyAI`
- `combat_system` — exports `CombatSystem`
- `balance_validator` — exports `validateBalance`
- `asset_manifest` — exports `assets` (array of `{ type, key, url }`)

These must be built and available at the expected relative paths before running this integration.