# three.js arcade racing template (small) — Neon Circuit

`threejs.racing_3d.small` · v1.0.11 · threejs · 3d:racing_3d · small

Third-person arcade racer in three.js on the shared runtime: closed spline track (oval / twisty / figure) with road ribbon, kerbs, scenery and Kenney CC0 race cars; arcade car physics with drift, boost and surface drag; AI drivers with lookahead, corner speed and rubber-banding; lap/position/countdown race logic; HUD with minimap; engine audio and generative music; ?online=1 ghost-car multiplayer over the Celaris relay. Knobs: track, laps, aiCount, difficulty, timeOfDay, accent colours, car colour.

## How to play

- **W / UP**: accelerate
- **S / DOWN**: brake, reverse
- **A D / LEFT RIGHT**: steer
- **SPACE**: handbrake drift
- **SHIFT**: boost
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `NEON CIRCUIT` | text | Title on the menu |
| `track` | choice | `oval` | oval / twisty / figure | Track layout |
| `laps` | int | `3` | 1 to 10 | Laps per race |
| `ai_count` | int | `3` | 0 to 7 | Opponent cars |
| `difficulty` | choice | `normal` | easy / normal / hard | Opponent speed and mistakes |
| `time_of_day` | choice | `sunset` | day / sunset / night | Sky, sun and fog |
| `car_color` | choice | `Red` | Red / Green / Orange / White | Player car |
| `accent` | string | `#35e0ff` | text | UI accent colour |
| `accent2` | string | `#ff2e9a` | text | UI second colour |

## Add-ons

- `threejs.racing_3d.ghost_lap` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — A translucent ghost car replays your best lap of the race so far, so every lap is a race against yourself; it appears once you have completed a lap.
- `threejs.racing_3d.item_boxes` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — Glowing item boxes sit across the road: drive through one to carry a boost, an oil slick or a shield (press E to use it). Cars at the back of the pack get better items, rivals use theirs too, and boxes come back a few seconds after they are taken.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Racing Kit — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
