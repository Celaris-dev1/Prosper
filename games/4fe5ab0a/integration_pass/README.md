# Phaser Coin Dash v2 – Integration Pass

## Overview
This integration unit wires together all previously built systems and provides a runnable **Phaser 3** game entry point.  
The core gameplay lives in `GameScene` (see `systems/asset_loader/index.ts`) and includes:

* Player movement (← / → arrow keys)  
* Falling coins (score +10) and bombs (instant game‑over)  
* 60‑second timer and score UI  
* Simple collision handling and game‑over screen  

## Project Structure
```
/systems/asset_loader/index.ts   – GameScene implementation (preload, create, update)
main.ts                           – Phaser.Game bootstrap
README.md                         – This file
```

## Prerequisites
* Node.js ≥ 18
* npm (or yarn)

## Setup
```bash
# Install dependencies
npm install phaser

# Compile TypeScript (if you use tsc)
npx tsc

# Run the game (served via a static file server)
npx http-server . -c-1
# Open http://localhost:8080 in a browser
```

> **Note:** The assets are generated at runtime using Phaser graphics, so no external image files are required.

## Development
* Edit `systems/asset_loader/index.ts` to tweak gameplay (spawn rates, speeds, etc.).
* The `main.ts` file can be adjusted for different canvas sizes or physics settings.

## Security Considerations
* This is a client‑only game; there are no server endpoints, therefore authentication and rate‑limiting are trivially satisfied (see security checklist in the build metadata).

## License
MIT