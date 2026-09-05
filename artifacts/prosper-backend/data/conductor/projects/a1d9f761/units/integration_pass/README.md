# Sky Sprint — Integration Pass

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build the project:
   ```bash
   npm run build
   ```

3. Run the development server:
   ```bash
   npm run dev
   ```

## Environment Variables

The game is client-side and does not require environment variables. If you later add a backend, set the following:

- `API_BASE_URL` — base URL for any server endpoints (optional).

## Deploy Guide

1. Build the production bundle:
   ```bash
   npm run build:prod
   ```

2. Deploy the `dist/` folder to any static hosting service (e.g., Netlify, Vercel, AWS S3).

3. Ensure all asset paths in `assets/` are correctly referenced relative to the deployed root.

## Architecture

The game integrates the following systems:

- **PlayerController** — handles movement, jumping, and sliding.
- **LevelSystem** — procedurally generates platforms and gaps.
- **EnemyAI** — controls enemy behavior.
- **CoinSystem** — manages coin spawning and collection.
- **CombatSystem** — resolves collisions and attacks.
- **UISystem** — displays score, health, and game-over screen.
- **BackgroundSystem** — renders parallax background.

All systems are wired in `GameScene` and updated each frame.