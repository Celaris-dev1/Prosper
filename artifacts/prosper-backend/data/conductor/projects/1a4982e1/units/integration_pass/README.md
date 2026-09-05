# Phaser Space Shooter

A 2D browser space shooter built with Phaser 3. Control a ship at the bottom, shoot descending enemy waves, survive escalating difficulty, and aim for a high score.

## Setup

1. **Install dependencies**  
   ```bash
   npm install
   ```

2. **Build the project**  
   ```bash
   npm run build
   ```

3. **Run the game**  
   ```bash
   npm start
   ```
   Open `http://localhost:8080` (or the port shown in the console) in your browser.

## Environment Variables

The game does not require any environment variables for local development. If you later add backend services (e.g., leaderboards), define them in a `.env` file and reference them via `process.env`.

## Deploy Guide

### Static Hosting (Recommended)

The build output in `dist/` is fully static. Deploy it to any static host:

- **Netlify**: Drag-and-drop the `dist/` folder or connect your repo.
- **Vercel**: Set build command `npm run build` and output directory `dist`.
- **GitHub Pages**: Push the `dist/` contents to a `gh-pages` branch.

### Docker

A simple `Dockerfile` can serve the static files:

```dockerfile
FROM nginx:alpine
COPY dist/ /usr/share/nginx/html
EXPOSE 80
```

Build and run:

```bash
docker build -t space-shooter .
docker run -p 8080:80 space-shooter
```

## Controls

- **Arrow Keys** – Move the ship
- **Space** – Shoot

## Architecture

The game integrates the following systems (each in its own unit):

- `player_controller` – Ship movement and shooting
- `combat_system` – Bullet collisions, score, lives
- `enemy_ai` – Enemy spawning and movement
- `balance_validator` – Difficulty scaling per wave
- `asset_manifest` – Central asset path definitions

All systems are wired together in `src/scenes/GameScene.ts`.