# Snake Eater Reborn v12 — Integration Pass

## Overview
This unit wires together all previously built systems into a single Phaser game entry point. It provides the central configuration, scene registration, and a barrel export for consistent imports.

## Setup

### Prerequisites
- Node.js ≥ 16
- npm or yarn

### Installation
```bash
npm install
```

### Environment Variables
Create a `.env` file in the project root (or set in your environment):

| Variable       | Default   | Description                          |
|----------------|-----------|--------------------------------------|
| `GAME_WIDTH`   | `800`     | Canvas width in pixels               |
| `GAME_HEIGHT`  | `600`     | Canvas height in pixels              |
| `BG_COLOR`     | `#1a1a2e` | Background color (hex)               |
| `DEBUG`        | `false`   | Enable Phaser physics debug          |

### Running Locally
```bash
npm run dev
```
This starts a development server (e.g., Vite) and serves the game at `http://localhost:5173`.

### Building for Production
```bash
npm run build
```
Outputs static assets to `dist/`.

## Deployment
The built game is a static client. Deploy the `dist/` folder to any static host (Netlify, Vercel, S3, etc.).

Example Netlify deploy:
```bash
netlify deploy --prod --dir=dist
```

## Integration Details
- `src/index.ts` re-exports all public APIs from dependency units, ensuring a single import source.
- `src/config.ts` centralizes Phaser configuration and reads environment variables.
- `src/main.ts` registers scenes and starts the game.

## Security Notes
- No backend endpoints; all logic runs client-side.
- Input validation is handled by Phaser input handlers and game logic.
- No secrets are stored in the client; environment variables are only used for non-sensitive configuration.

## Testing
Unit tests for individual systems are in their respective units. Integration tests will be added in a later chunk.