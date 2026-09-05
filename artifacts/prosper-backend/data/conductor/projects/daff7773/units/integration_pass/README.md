# Phaser Coin Dash Mini

A tiny 2D browser arcade game built with Phaser 3. The player moves left/right at the bottom of the screen, catching falling coins for points while avoiding falling bombs. The game lasts 60 seconds, with a score display and a game-over screen.

## Setup

1. **Install dependencies**  
   ```bash
   npm install
   ```

2. **Run the development server**  
   ```bash
   npm run dev
   ```
   This starts a local server (default port `5173`) and opens the game in your browser.

3. **Build for production**  
   ```bash
   npm run build
   ```
   Output is written to `dist/`.

## Environment Variables

The game is fully client-side and does not require any environment variables. If you wish to customise the game, you can set the following optional variables in a `.env` file:

| Variable | Description | Default |
|----------|-------------|---------|
| `GAME_WIDTH` | Canvas width in pixels | `800` |
| `GAME_HEIGHT` | Canvas height in pixels | `600` |
| `GAME_DURATION` | Game duration in seconds | `60` |

These are read in `src/config.ts` and `src/scenes/GameScene.ts` (via `process.env`). They are optional; the game works without them.

## Deploy Guide

The build output is a static set of files. Deploy to any static hosting service (Netlify, Vercel, GitHub Pages, S3, etc.):

1. Run `npm run build`.
2. Upload the contents of `dist/` to your hosting provider.
3. Ensure the server is configured to serve `index.html` as the entry point.

No server-side logic is required.

## Project Structure

- `src/main.ts` – Entry point, creates the Phaser game.
- `src/config.ts` – Game configuration (size, physics, scene registration).
- `src/scenes/GameScene.ts` – Main game scene (player movement, collisions, scoring, timer).
- `src/ui_system/` – UI manager (from `ui_system` unit).
- `src/core_gameplay/` – Object spawner and game logic (from `core_gameplay` unit).

## Dependencies

This integration pass relies on the following units (already built):

- `core_gameplay` – Provides `ObjectSpawner` for spawning coins and bombs.
- `ui_system` – Provides `UIManager` for score, timer, and game-over display.
- `asset_manifest` – Asset loading definitions (used in `preload` if assets are added).
- `design_subagent` – Visual design guidelines (applied in the scene).

## License

MIT