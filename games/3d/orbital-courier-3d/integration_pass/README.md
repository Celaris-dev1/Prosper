# Orbital Courier 3D

3D arcade space game rendered with three.js. Pilot a courier ship through an endless field of asteroid clusters in deep space, dodging asteroids that tumble past at increasing speed.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build the project:
   ```bash
   npm run build
   ```

3. Start the development server:
   ```bash
   npm run dev
   ```

## Environment Variables

No environment variables are required for local development. For deployment, set the following if needed:

- `NODE_ENV` – `production` for optimized builds.

## Deployment

### Static Hosting (e.g., Netlify, Vercel)

1. Build the project: `npm run build`.
2. Deploy the `dist/` directory to your static host.

### Docker

A `Dockerfile` is not included; use a static server like `nginx` to serve the built files.

## Controls

- Arrow keys / WASD – move ship
- Space – fire
- Enter – start game

## Architecture

- `src/main.ts` – entry point, renderer, game loop
- `src/GameScene.ts` – scene setup, system integration
- `src/index.ts` – bootstraps the game

## Dependencies

- three.js
- player_controller
- combat_system
- economy_engine
- faction_system