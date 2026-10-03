# three.js dungeon crawler template (large) — Crypt Delve

`threejs.third_person_3d.large` · v1.0.3 · threejs · 3d:third_person_3d · large

Third-person action dungeon crawler in three.js on the shared runtime: seeded procedural floors (rooms, corridors, key room, locked exit gate) built with instanced Kenney CC0 mini-dungeon pieces, a rigged hero with melee swing and dodge roll, orc enemies that patrol, chase over a flow field and attack, a boss on the last floor, chests, keys, potions, coins and traps, minimap and HUD, floating damage numbers; connectivity of every generated floor is proven in tests. Knobs: floors, difficulty, seed, hero, accent colours. ?online=1 co-op ghosts on a shared seed. Add-ons (large): Kills within three seconds of each other build a combo: a counter with a draining timer shows at the top of the screen and every kill past the first adds bonus score that grows with the combo.; From the second floor on, each floor carries one random rule announced on arrival: haste (enemies move faster), brittle (enemies have less health), vampiric (kills heal you) or bounty (kills pay extra coins and score). The choice is deterministic per floor, so a replay of the same dungeon has the same rules.; Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: move
- **SPACE / click**: sword swing
- **SHIFT**: dodge roll (i-frames)
- **E**: open chest / gate
- **Q**: drink potion
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `CRYPT DELVE` | text | Title on the menu |
| `floors` | int | `3` | 1 to 8 | Floors to descend; the last one has the Warden boss |
| `difficulty` | choice | `normal` | easy / normal / hard | Enemy health, damage and count |
| `seed` | int | `0` | 0 to 999999 | 0 = random dungeon each run; any other number gives the same dungeon (and a shared one in co-op) |
| `hero` | choice | `character-human` | character-human / character-orc | Player character model |
| `accent` | string | `#ffb347` | text | UI accent colour |
| `accent2` | string | `#c0392b` | text | UI second colour |

## Add-ons

- `threejs.common_3d.perf_overlay` (included) — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Mini Dungeon — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
