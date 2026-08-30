# Fruit Catch v2 - Integration Pass

This unit wires together the core gameplay, UI, asset manifest, and design systems into a single Phaser entry point.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Ensure the following units are present and built:
   - `core_gameplay` (provides `src/scenes/GameScene.ts`)
   - `ui_system` (provides `src/scenes/UIScene.ts`)
   - `asset_manifest` (provides `src/assets/assetManifest.ts`)
   - `design_subagent` (provides visual assets referenced by the manifest)

3. Build and run:
   ```bash
   npm run build
   npm start
   ```

## Environment Variables

| Variable       | Description                          | Default |
|----------------|--------------------------------------|---------|
| `NODE_ENV`     | Set to `development` for debug mode  | `production` |
| `API_ENDPOINT` | Optional backend endpoint (unused)   | empty   |

## Deploy Guide

- **Static hosting**: Build outputs to `dist/`. Deploy the contents to any static file server (e.g., Nginx, S3, Netlify).
- **Development**: Use `npm run dev` for a live-reload server.
- **Production**: Run `npm run build` and serve `dist/` with HTTPS.

## Verification

1. Run `npm run build` — ensure no TypeScript import errors.
2. Start the game and confirm the basket moves, fruit falls, and UI updates.
3. Check browser console for any missing asset or scene errors.