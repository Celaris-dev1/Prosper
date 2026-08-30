# Snake Eater Reborn v12 — Integration Pass

This unit wires together the core systems of the game: design, assets, gameplay, and UI. It provides the entry point and configuration for the Phaser client.

## Setup

1. **Install dependencies** (assuming a monorepo with the dependent units already present):
   ```bash
   npm install
   ```

2. **Build the project**:
   ```bash
   npm run build
   ```

3. **Run the development server**:
   ```bash
   npm run dev
   ```

## Environment Variables

No environment variables are required for this client. All configuration is static in `src/config.ts`.

## Deploy Guide

1. **Production build**:
   ```bash
   npm run build:prod
   ```

2. **Deploy the `dist/` folder** to any static file host (e.g., Nginx, S3, Netlify).

3. **Ensure the server serves `index.html` as the entry point** and allows SPA fallback if needed.

## Integration Notes

- The `MainScene` in `src/integration.ts` instantiates the managers from the dependent units:
  - `DesignManager` from `design_subagent`
  - `AssetManifest` from `asset_manifest`
  - `GameplayManager` from `core_gameplay`
  - `UIManager` from `ui_system`
- These managers are expected to expose `preload`, `create`, and `update` methods (or equivalent) and to handle their own lifecycle within the Phaser scene.
- The asset manifest is responsible for loading all game assets; the integration calls `loadAssets()` during `preload`.

## Verification

1. Run the dev server and open the browser.
2. Confirm the game canvas appears and the snake can be controlled.
3. Verify that food pellets spawn and the snake grows.
4. Confirm collision with walls and tail triggers game over.
5. Check that the UI (score, game over screen) updates correctly.

## Security

- No backend endpoints are used; all logic runs client-side.
- Input is handled by Phaser's input system; no raw user input is executed.
- No secrets or API keys are stored in the codebase.