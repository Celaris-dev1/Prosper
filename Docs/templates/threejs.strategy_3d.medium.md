# three.js tower defense template (medium) — Bastion Rush

`threejs.strategy_3d.medium` · v1.0.0 · threejs · 3d:strategy_3d · medium

3D tower defense in three.js on the shared runtime: three hand-laid maps with a walkable path, instanced Kenney CC0 tower-defense tiles, three tower types (arrow, cannon with splash, frost with slow) each upgradable twice and sellable, UFO enemies of four kinds with a boss, ten waves, gold and lives, pick-and-place with a hover cursor, range ring and a wave timer. Pathing, wave balance and the economy are proven by a headless sim in tests. Knobs: map, difficulty, starting gold, lives, waves, accent colours. ?online=1 co-op mirrors every build, upgrade and sale between players. Add-ons (medium): Adds five more, harder waves after the original ten, with a boss every third wave, so a strong defence has something left to fight.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: pan the camera
- **1 / 2 / 3**: pick a tower
- **CLICK**: build on grass / select a tower
- **U / X**: upgrade / sell selected
- **SPACE**: start next wave
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `BASTION RUSH` | text | Title on the menu |
| `map` | choice | `meadow` | meadow / switchback / spiral | Which map to defend |
| `difficulty` | choice | `normal` | easy / normal / hard | Enemy health, starting gold and lives |
| `start_gold` | int | `175` | 50 to 1000 | Gold at the start (before the difficulty multiplier) |
| `lives` | int | `20` | 1 to 100 | Lives (before the difficulty multiplier) |
| `waves` | int | `10` | 1 to 10 | Waves to survive |
| `accent` | string | `#7cf2c2` | text | UI accent colour |
| `accent2` | string | `#ff8a5c` | text | UI second colour |

## Add-ons

- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.
- `threejs.strategy_3d.extra_waves` (included) — Adds five more, harder waves after the original ten, with a boss every third wave, so a strong defence has something left to fight.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Sci Fi Sounds — Kenney (www.kenney.nl)
- Kenney Tower Defense Kit — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
