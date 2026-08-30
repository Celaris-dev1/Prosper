# Snake Eater Arcade Deluxe R2

A polished arcade snake game with multiple levels, rising speed, power-ups, maze obstacles, persistent high-score leaderboard, and retro sound effects.

## Setup

### Prerequisites
- Node.js (v18 or later)
- npm or yarn

### Installation
1. Clone the repository.
2. Navigate to the project root.
3. Run `npm install` to install dependencies.

### Development
Run `npm run dev` to start the Vite development server. Open the provided local URL (usually `http://localhost:5173`) in your browser.

### Production Build
Run `npm run build` to create an optimized production build in the `dist/` directory.

### Deployment
Deploy the contents of `dist/` to any static file host (e.g., Netlify, Vercel, GitHub Pages, or an S3 bucket). No server-side configuration is required.

## Environment Variables
This project does not require any environment variables for basic operation. If you wish to enable debug mode or adjust game parameters, you can set the following optional variables:

- `VITE_DEBUG_MODE` – set to `true` to enable Phaser debug rendering (default: `false`).
- `VITE_LEADERBOARD_API` – URL of a custom leaderboard API (if you want to replace the local storage backend). If not set, the game uses `localStorage`.

## Game Controls
- **Arrow keys / WASD** – move the snake
- **Space** – pause/resume
- **Enter** – confirm selections in menus

## Architecture
The game is built with Phaser 3 and TypeScript. The main entry point is `src/main.ts`, which initializes the game and registers all scenes. Scenes are organized under `src/scenes/`:

- `BootScene` – loads assets from the asset manifest
- `MenuScene` – main menu
- `SettingsScene` – game settings (difficulty, sound, etc.)
- `GameScene` – core gameplay (snake movement, collisions, power-ups, obstacles)
- `UIScene` – HUD overlay (score, lives, level)
- `PauseScene` – pause menu
- `GameOverScene` – game over screen with score submission
- `LeaderboardScene` – persistent high-score table

## Asset Manifest
All game assets are declared in `src/asset_manifest.ts`. The `BootScene` loads them automatically. Supported types: `image`, `spritesheet`, `audio`.

## Testing
Run `npm run test` to execute the test suite (if tests are added). Tests are located in the `test/` directory.

## License
MIT