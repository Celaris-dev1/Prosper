# Phaser tower defense template (small) — Bastion Road

`phaser.tower_defense.small` · v1.1.3 · phaser · wave_defense · small

Hand-perfected Kenney-asset top-down tower defense (family wave_defense): a tile-grid map with grass/road/build-pad tiles, waypoint path for enemies, 8 waves of rising difficulty (fast runners, tanks, a boss on wave 8), 3 tower types (fast gun, splash cannon, frost), click-to-place and click-to-upgrade/sell towers, rotating turrets firing real projectiles, gold economy, lives/HUD strip, win and lose conditions, styled menu and game-over screens with restart.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `BASTION ROAD` | text | Title on the menu |
| `waves` | int | `8` | 1 to 8 | Waves to survive |
| `start_gold` | int | `120` | 50 to 1000 | Gold at the start |
| `lives` | int | `10` | 1 to 50 | Lives at the start |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Tower Defense (top-down) — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
