# Snake Eater Arcade Deck

A polished arcade snake game with full level progression, power-ups, maze obstacles, and persistent scoreboard.

## Setup

1. **Install dependencies**
   ```bash
   npm install
   ```

2. **Environment variables**
   Copy `.env.example` to `.env` and adjust values as needed.

3. **Run in development**
   ```bash
   npm run dev
   ```

4. **Build for production**
   ```bash
   npm run build
   ```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `API_ENDPOINT` | Base URL for any backend API (optional) | empty |
| `LEADERBOARD_ENDPOINT` | Endpoint for score submission/retrieval | empty |
| `ANALYTICS_ENABLED` | Set to `true` to enable analytics | `false` |
| `NODE_ENV` | `development` or `production` | `development` |

## Deploy Guide

### Static Hosting (Netlify, Vercel, GitHub Pages)

1. Build the project: `npm run build`
2. Deploy the `dist/` folder to your static host.
3. Ensure the host rewrites all routes to `index.html` for SPA support (if using client-side routing).

### Docker

A `Dockerfile` is provided (if applicable). Build and run:

```bash
docker build -t snake-eater .
docker run -p 8080:80 snake-eater
```

### Environment Variables in Production

Set environment variables in your hosting platform's dashboard. For static hosts, use build-time environment variables (e.g., `VITE_` prefix if using Vite). The game reads `process.env` at runtime; for static builds, inline them during build.

## Architecture

The game is built with Phaser 3 and TypeScript. Scenes are modular:

- `core_gameplay` – main snake logic
- `ui_system` – HUD and menus
- `levels_progression` – level flow and difficulty
- `powerups` – power-up spawning and effects
- `obstacles` – maze generation and collision
- `scoreboard` – local and remote score persistence
- `audio_sfx` – sound effects and music
- `settings_menu` – user preferences
- `pause` – pause overlay

The entry point `src/main.ts` wires all scenes into the Phaser game instance.