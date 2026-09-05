# Godot 3D Build v2 – Integration Pass

## Overview
This unit wires together the core gameplay, UI, asset manifest, and design subsystems
into a runnable Godot 4 project. The entry point is `main.tscn` which loads
`GameManager` and connects it to a simple on‑screen score display.

## Project Structure
```
project/
├─ Main.tscn          # Legacy placeholder (not used)
├─ main.tscn          # Entry scene – loads `main.gd`
├─ main.gd            # Bootstraps the game
├─ game_manager.gd   # Central game logic (score, collisions)
├─ test_game_manager.gd  # Integration test
├─ README.md
└─ project.godot
```

## Setup

1. **Install Godot 4** – download from https://godotengine.org.
2. **Open the project** – launch Godot and open the folder containing this `project.godot`.
3. **Run the game** – press **F5** or click **Play Scene** on `main.tscn`.

## Environment Variables
No environment variables are required for this unit.

## Deploy Guide
The game can be exported using Godot’s export templates:
1. Open **Project → Export**.
2. Add a target (e.g., Windows Desktop, HTML5).
3. Click **Export Project**.

## Testing
Run the integration test from the Godot editor:

1. Open `test_game_manager.gd`.
2. Press **Run** (or use the built‑in test runner if you have GUT installed).

The test validates that the `GameManager` correctly updates the score and emits
the `score_updated` signal.