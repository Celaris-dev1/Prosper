# Omarchy Migration Smoke Test

A tiny single-screen arcade dodge game built with Phaser 3 and TypeScript. The player moves left and right to avoid falling blocks, with a score counter that increments over time and a simple game over screen with restart.

## Setup

1. **Install dependencies** (requires Node.js 16+ and npm):
   ```bash
   npm install
   ```

2. **Run the development server**:
   ```bash
   npm run dev
   ```
   This starts a Vite dev server (or your preferred bundler) and opens the game at `http://localhost:5173` (or the port shown in the console).

3. **Build for production**:
   ```bash
   npm run build
   ```
   The output will be in the `dist/` directory.

## Environment Variables

This project currently has **no required environment variables**. If you later add server-side features, create a `.env` file in the root and reference variables via `import.meta.env` (Vite) or `process.env` (Node). Never hardcode secrets.

## Deploy Guide

The built game is a static bundle. Deploy the `dist/` folder to any static hosting service:

- **Netlify**: Drag-and-drop `dist/` or connect your repo.
- **Vercel**: Use the "Static" preset and set output directory to `dist`.
- **GitHub Pages**: Push `dist/` to a `gh-pages` branch or use an action.

Ensure the server rewrites all routes to `index.html` if you enable client-side routing (not needed for this single-scene game).

## Project Structure

- `config.ts` – Phaser game configuration.
- `main.ts` – Entry point that boots the game.
- `GameScene.ts` – Main scene with gameplay logic.
- Dependencies (external units): `core_gameplay`, `ui_system`, `asset_manifest`, `design_subagent`.

## Controls

- **Left/Right arrow keys** – move the player.
- **Restart** – click the button on the game over screen.

## License

MIT (or your chosen license).