# PongShip

A single-scene Phaser 3 Pong game. The ball bounces off the top, bottom, left, and right walls. The left paddle is controlled with **W/S**, the right paddle with **Up/Down**. Score text appears at the top when the ball passes a paddle.

## Setup

1. **Install dependencies**  
   ```bash
   npm install
   ```

2. **Run the development server**  
   ```bash
   npm run dev
   ```
   This starts Vite and serves the game at `http://localhost:5173`.

3. **Build for production**  
   ```bash
   npm run build
   ```
   The output is placed in the `dist/` directory.

## Environment Variables

No environment variables are required. The game runs entirely client-side.

## Deploy Guide

1. Build the project:
   ```bash
   npm run build
   ```
2. Deploy the contents of the `dist/` folder to any static hosting service (e.g., Netlify, Vercel, GitHub Pages, or an S3 bucket).
3. Ensure the server is configured to serve `index.html` as the entry point and to handle client-side routing (if any). Since this is a single-page game, no special routing is needed.

## Project Structure

```
├── index.html
├── src/
│   ├── config.ts
│   ├── main.ts
│   └── scenes/
│       └── PongScene.ts
```

## Controls

- **Left paddle**: `W` (up), `S` (down)
- **Right paddle**: `ArrowUp` (up), `ArrowDown` (down)

## Gameplay

- The ball starts moving in a random direction.
- It bounces off the top and bottom walls.
- If the ball passes the left or right edge, the opposing player scores and the ball resets to the center.
- The score is displayed at the top of the screen.