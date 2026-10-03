# Phaser racing template (small) — Turbo Circuit

`phaser.racing.small` · v1.0.2 · phaser · racing · small

Hand-perfected Kenney-asset top-down racer (family racing) in the generated integration layout: arcade car physics (acceleration, braking, speed-scaled steering, drift/grip), 3 tile-grid tracks with camera lerp follow, off-road slowdown on grass/sand, barrier collisions, 3 AI opponents following waypoint lines with randomness and rubber-banding, checkpoint gates in order (no cutting), 3-lap races with countdown 3-2-1-GO, tyre-mark and dust effects, engine/collision sounds, HUD (lap x/3, position 1st-4th, race timer, best lap, minimap), win by finishing 1st-3rd on all 3 tracks for champion vs 4th = lose/retry.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `TURBO CIRCUIT` | text | Title on the menu |
| `laps` | int | `3` | 1 to 9 | Laps per race |
| `ai_count` | int | `3` | 0 to 3 | Opponent cars |
| `tracks` | int | `3` | 1 to 3 | Tracks in a championship |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Racing Pack — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
