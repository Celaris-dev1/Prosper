# PongCheck

A single-scene Phaser 3 game. The ball bounces off all four walls. Two paddles are controlled by W/S (left) and Arrow Up/Down (right).

## Setup

1. Install dependencies:
   ```bash
   npm install
   ```

2. Build and run:
   ```bash
   npm run build
   npm start
   ```
   Or use a dev server:
   ```bash
   npm run dev
   ```

## Environment Variables

No environment variables are required. The game runs entirely client-side.

## Deploy Guide

Build the project and serve the `dist/` directory with any static file server (e.g., Nginx, Netlify, Vercel). Ensure the server is configured to serve `index.html` as the entry point.

## Controls

- **Left paddle**: W (up), S (down)
- **Right paddle**: Arrow Up, Arrow Down

## Project Structure

- `src/main.ts` – Entry point, creates the Phaser game.
- `src/config.ts` – Phaser game configuration.
- `src/scenes/PongScene.ts` – Main gameplay scene.