# ccx_l3test_phaser2

A small single-player Phaser platformer for L3 verification testing. The player runs and jumps across platforms, collects coins to increase score, avoids obstacles, and reaches the goal.

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Run the development server:
   ```bash
   npm run dev
   ```
   This starts a local server (e.g., `http://localhost:8080`) with hot reloading.

3. Build for production:
   ```bash
   npm run build
   ```
   The output will be in the `dist/` directory.

## Environment Variables

No environment variables are required. The game runs entirely client-side.

## Deploy Guide

1. Build the project:
   ```bash
   npm run build
   ```

2. Serve the `dist/` directory with any static file server (e.g., Nginx, Apache, or a simple HTTP server):
   ```bash
   npx serve dist
   ```

3. Ensure the server is configured to serve `index.html` as the entry point and to handle client-side routing (if any).

## Testing

Run the integration test:
```bash
npm test
```

## Project Structure

- `src/main.ts` – Entry point, initializes the Phaser game.
- `src/config.ts` – Game configuration (dimensions, physics, scenes).
- `src/scenes/` – Game scenes (Boot, Menu, Game, etc.).
- `src/entities/` – Player, enemies, coins, obstacles.
- `src/systems/` – Level generation, collision handling, scoring.

## Dependencies

- Phaser 3
- TypeScript
- Node.js (for tooling)

## License

MIT