# Brick Blaster — Neon Breakout

Classic breakout arcade game built with Phaser 3 and TypeScript.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Run the development server:
   ```bash
   npm run dev
   ```

3. Open the URL shown in the terminal (usually `http://localhost:5173`).

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GAME_WIDTH` | Canvas width in pixels | `800` |
| `GAME_HEIGHT` | Canvas height in pixels | `600` |
| `PADDLE_SPEED` | Paddle movement speed (px/s) | `400` |
| `BALL_SPEED` | Ball initial speed (px/s) | `300` |

These can be set in a `.env` file at the project root. The game reads them at runtime via `import.meta.env` (Vite) or `process.env` (Node).

## Deploy

### Static Hosting (Netlify, Vercel, GitHub Pages)

1. Build the project:
   ```bash
   npm run build
   ```
2. Deploy the `dist/` folder to your static host.

### Docker

A `Dockerfile` is provided for containerized deployment:

```bash
docker build -t brick-blaster .
docker run -p 8080:80 brick-blaster
```

## Architecture

- `src/main.ts` — Entry point, creates Phaser game instance.
- `src/config.ts` — Game configuration and constants.
- `src/GameScene.ts` — Main scene wiring core gameplay and UI systems.
- `core_gameplay` — Physics, paddle, ball, brick logic.
- `ui_system` — Score display, game over screen, HUD.

## Controls

- **Left/Right Arrow** — Move paddle.

## License

MIT