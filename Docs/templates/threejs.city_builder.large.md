# three.js hex city builder template (large) — Hexhaven

`threejs.city_builder.large` · v1.0.1 · threejs · 3d:strategy_3d · large

3D hex-grid city builder in three.js on the shared runtime: a seeded island of grass, forest, rock and sea built from instanced Kenney CC0 hexagon-kit tiles, six buildings (house, farm, lumber camp, mine, mill, market) with terrain rules, adjacency bonuses (mills boost farms, markets like houses) and rising costs, food, housing and population with starvation, a day clock with game speed, a population goal against a day limit, demolish with refund, drifting boats, sounds and a score. The economy and island generator are pure modules proven by a headless sim over many seeds and whole cities. Knobs: difficulty, goal, days, seed, day length, accent colours. ?online=1 co-op mirrors every build and demolition between players. Add-ons (large): The sun moves with the days: warm dawn, bright noon, orange dusk, dim blue night, with the sky tint following.; Every few days something happens to the town: a bumper harvest, a storm, a travelling caravan or a fire, so a plan has to survive surprises.; Every ten days a merchant ship sails in from the sea, docks at the shore and pays coins that grow with the number of markets.; Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: pan the camera
- **1-6**: pick a building
- **CLICK**: build on a hex
- **X**: demolish mode
- **F**: game speed 1x / 2x / 3x
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `HEXHAVEN` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Building costs, food eaten and starting stock |
| `goal` | int | `80` | 10 to 200 | Citizens needed to win |
| `days` | int | `90` | 20 to 400 | Days before the game is lost |
| `seed` | int | `7` | 1 to 99999 | Island seed (same seed, same island) |
| `day_length` | int | `3` | 1 to 10 | Seconds per day at 1x speed |
| `accent` | string | `#f4c95d` | text | Accent colour |
| `accent2` | string | `#7ad66b` | text | Second accent colour |

## Add-ons

- `threejs.common_3d.perf_overlay` (included) — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.
- `threejs.strategy_3d.day_night` (included) — The sun moves with the days: warm dawn, bright noon, orange dusk, dim blue night, with the sky tint following.
- `threejs.strategy_3d.random_events` (included) — Every few days something happens to the town: a bumper harvest, a storm, a travelling caravan or a fire, so a plan has to survive surprises.
- `threejs.strategy_3d.trade_ships` (included) — Every ten days a merchant ship sails in from the sea, docks at the shore and pays coins that grow with the number of markets.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Hexagon Kit — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
