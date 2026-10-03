# three.js 3D platformer template (large) — Sky Hop

`threejs.platformer_3d.large` · v1.0.3 · threejs · 3d:platformer_3d · large

Third-person 3D platformer in three.js on the shared runtime: three data-defined levels (meadow, frost ridge, sky tower) built from Kenney CC0 block-kit pieces, with moving platforms, springs, spikes, saws, spike blocks, coins, checkpoints and a goal flag; a rigged Kenney character with idle/walk/sprint/jump/fall/die animation, coyote time, jump buffering, variable-height jump and moving-platform carry; every jump is proven reachable by a level solvability check; camera orbit, sound effects and generative music; ?online=1 co-op ghosts over the Celaris relay. Knobs: startLevel, lives, difficulty, character, accent colours. Add-ons (large): Press jump again in mid-air for a second, slightly weaker jump (with a ring of dust under the feet); landing refills it. The extra jump never fires on the ground or in the short grace time after leaving a ledge, so the normal jump feels the same.; A small timer in the corner counts each level and compares it with your best time (kept in the browser); finishing a level shows the time and the difference to your best, with a gold mark for a new record.; Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: move
- **SPACE**: jump (hold = higher)
- **Q / E or right-drag**: turn the camera
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `SKY HOP` | text | Title on the menu |
| `start_level` | int | `1` | 1 to 3 | First level |
| `lives` | int | `3` | 1 to 9 | Lives per run |
| `difficulty` | choice | `normal` | easy / normal / hard | Hazard density |
| `character` | choice | `oobi` | oobi / oodi / ooli / oopi / oozi | Player character |
| `accent` | string | `#ffd23f` | text | UI accent colour |
| `accent2` | string | `#ff6b6b` | text | UI second colour |

## Add-ons

- `threejs.common_3d.perf_overlay` (included) — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Platformer Kit — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
