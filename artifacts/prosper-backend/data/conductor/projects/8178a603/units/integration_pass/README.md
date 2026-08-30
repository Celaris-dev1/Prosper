# Fruit Catch v2 CCX-Prove

A 2D arcade fruit-catch game built with Phaser 3. Control a basket with the left/right arrow keys, catch falling fruit, avoid bombs, and score points.

## Setup

### Prerequisites
- Node.js (v18 or later)
- npm or yarn

### Installation
```bash
npm install
```

### Development
```bash
npm run dev
```
This starts a local dev server (e.g., Vite) and opens the game in your browser.

### Production Build
```bash
npm run build
```
Outputs optimized static files to `dist/`.

## Environment Variables

The game is fully client-side and does not require any environment variables for basic operation. If you wish to configure game parameters (e.g., difficulty, asset URLs), create a `.env` file in the root:

| Variable | Description | Default |
|----------|-------------|---------|
| `GAME_WIDTH` | Canvas width in pixels | `800` |
| `GAME_HEIGHT` | Canvas height in pixels | `600` |
| `GAME_GRAVITY` | Vertical gravity for falling objects | `300` |

These are read at build time and injected into the game config.

## Deploy Guide

The built `dist/` folder contains static assets. Deploy to any static hosting service (Netlify, Vercel, GitHub Pages, S3, etc.).

### Example: Netlify
1. Build: `npm run build`
2. Set build command: `npm run build`
3. Set publish directory: `dist`

### Example: GitHub Pages
1. Build: `npm run build`
2. Push the `dist/` folder to a `gh-pages` branch.

## Project Structure

```
src/
  config.ts          # Phaser game configuration
  main.ts            # Entry point
  scenes/            # Boot, Preload, Game, UI scenes
  entities/          # Player, Fruit, Bomb classes
  systems/           # Score, Collision, Spawn systems
  assets/            # Static assets (images, audio)
```

## Testing

```bash
npm test
```
Runs integration tests that verify the game configuration and scene registration.

## License

MIT