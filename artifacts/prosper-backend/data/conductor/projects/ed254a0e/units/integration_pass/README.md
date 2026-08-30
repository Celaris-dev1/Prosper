# Flappy Orbit v3

A single-player arcade game where you tap to make a satellite flap through incoming asteroids.

## Setup

1. Install dependencies: `npm install`
2. Run the development server: `npm run dev`
3. Open the browser at the provided URL.

## Environment Variables

- `GAME_WIDTH` (optional): Width of the game canvas (default: 800)
- `GAME_HEIGHT` (optional): Height of the game canvas (default: 600)
- `GAME_GRAVITY` (optional): Gravity value for physics (default: 0)

## Deploy

Build the project: `npm run build`
Deploy the `dist` folder to any static hosting service (e.g., Netlify, Vercel, GitHub Pages).

## Security

- No backend endpoints, so no authentication or rate limiting needed.
- All user input is validated in the game logic.
- No secrets are hardcoded.