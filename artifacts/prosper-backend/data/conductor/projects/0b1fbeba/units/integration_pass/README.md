# Snake Eater Live

A snake arcade game built with Phaser 3.

## Setup

1. Install dependencies:
   ```
   npm install
   ```

2. Run the development server:
   ```
   npm run dev
   ```

3. Open the browser at the provided URL (usually http://localhost:8080).

## Environment Variables

No environment variables are required for local development.

## Deploy

To build for production:
```
npm run build
```

The output will be in the `dist` folder. Deploy the contents of `dist` to any static file server (e.g., Netlify, Vercel, GitHub Pages).

## Project Structure

- `src/main.ts` - Entry point
- `src/game.ts` - Phaser game configuration
- `src/scenes.ts` - Scene definitions (Menu, Game, GameOver)
- `src/` - Additional source files

## Dependencies

- `phaser` - Game engine
- `core_gameplay` - Core snake game logic
- `ui_system` - UI components (buttons, text)
- `asset_manifest` - Asset loading manifest
- `design_subagent` - Design tokens (colors, fonts)