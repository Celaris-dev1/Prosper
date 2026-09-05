# Doc Verification Build v1

A compact three-dimensional arcade game built with Phaser 3. Fly a low-poly spaceship through a tunnel of obstacles, dodge rotating barriers, collect energy orbs, and survive with three lives.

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

## Build for Production

```bash
npm run build
```

The output will be in the `dist/` folder. Deploy the contents of `dist/` to any static file host (Netlify, Vercel, GitHub Pages, etc.).

## Environment Variables

The game reads the following optional environment variables:

| Variable       | Default | Description                          |
|----------------|---------|--------------------------------------|
| `GAME_WIDTH`   | `800`   | Canvas width in pixels               |
| `GAME_HEIGHT`  | `600`   | Canvas height in pixels              |
| `GAME_DEBUG`   | `false` | Enable Phaser physics debug overlay  |

These are read in `src/config.ts` and applied to the Phaser game config. If not set, the defaults are used.

## Deploy Guide

1. Build the project: `npm run build`
2. Upload the `dist/` directory to your static host.
3. Ensure the host serves `index.html` as the entry point.
4. No server-side configuration is required; the game runs entirely client-side.

## Controls

- Arrow keys / WASD to move the spaceship.
- Avoid red obstacles.
- Collect yellow orbs to increase score.
- You have 3 lives; losing all ends the game. Click to restart.

## Project Structure

```
src/
  main.ts          # Entry point
  config.ts        # Phaser game configuration
  scenes/
    GameScene.ts   # Main gameplay scene
```

## Security

- No external API calls; all game logic is client-side.
- Input is handled via Phaser's built-in keyboard system.
- No secrets or sensitive data are stored or transmitted.