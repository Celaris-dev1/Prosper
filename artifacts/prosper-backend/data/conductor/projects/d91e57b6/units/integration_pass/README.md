# Live Verify Test

A compact 2D platformer built with Phaser 3 and TypeScript. The player jumps over gaps, collects coins, and reaches a flag. Includes a main menu, score, three lives, and a game-over screen.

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

No environment variables are required. The game is fully client-side and uses procedurally generated textures.

## Deployment

Build the project for production:

```bash
npm run build
```

The output will be in the `dist/` folder. Deploy the contents of `dist/` to any static file host (e.g., Netlify, Vercel, GitHub Pages, or an S3 bucket).

## Controls

- **Arrow keys / A/D** – Move left/right
- **Space** – Jump (double-jump supported)
- **Space** – Start game / restart after game over

## Gameplay

- Collect coins to increase your score.
- Avoid falling into gaps – each fall costs a life.
- Reach the flag to win.
- You have three lives; the game ends when all are lost.

## Security Notes

- No backend endpoints exist; all logic runs client-side.
- A client-side rate limiter is included for any future network calls.
- All user input is validated through Phaser's input system and clamped to game bounds.
- No secrets or sensitive data are stored in the codebase.