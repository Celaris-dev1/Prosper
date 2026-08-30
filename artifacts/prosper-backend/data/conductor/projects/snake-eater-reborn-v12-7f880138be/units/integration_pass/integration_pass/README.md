# Snake Eater Reborn v12 — Integration Pass

This unit wires together the core gameplay, UI system, and asset manifest into a single Phaser application.

## Setup

1. **Install dependencies** (from the project root):
   ```bash
   npm install
   ```

2. **Build the TypeScript**:
   ```bash
   npm run build
   ```

3. **Run the development server**:
   ```bash
   npm run dev
   ```
   Open `http://localhost:8080` (or the port shown in the console).

## Environment Variables

The following environment variables are optional and have sensible defaults:

| Variable       | Default | Description                          |
|----------------|---------|--------------------------------------|
| `GAME_WIDTH`   | `800`   | Canvas width in pixels               |
| `GAME_HEIGHT`  | `600`   | Canvas height in pixels              |
| `GAME_DEBUG`   | `false` | Enable Phaser physics debug overlay  |

Example:
```bash
GAME_WIDTH=1024 GAME_HEIGHT=768 GAME_DEBUG=true npm run dev
```

## Deploy Guide

### Static Hosting (e.g., Netlify, Vercel, GitHub Pages)

1. Build the project:
   ```bash
   npm run build
   ```
2. Deploy the `dist/` directory to your static host.
3. Ensure the host serves `index.html` as the entry point.

### Docker (optional)

A `Dockerfile` is not included in this unit; add one at the project root if needed. The build output is static, so any web server works.

## Project Structure

- `integration_pass/main.ts` — entry point, creates the Phaser game.
- `integration_pass/gameConfig.ts` — builds the Phaser configuration.
- `core_gameplay/` — game logic (scenes, entities, collision).
- `ui_system/` — UI overlays and HUD.
- `asset_manifest/` — asset list for preloading.

## Security Notes

- No backend endpoints; all logic runs client-side.
- Environment variables are validated with defaults; no secrets are hardcoded.
- Inputs from the environment are sanitized (numeric checks).