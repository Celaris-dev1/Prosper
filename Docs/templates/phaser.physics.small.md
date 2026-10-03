# Phaser physics template (small) — Crate Toppler

`phaser.physics.small` · v1.0.2 · phaser · physics_toy · small

Hand-perfected Kenney-asset Matter.js slingshot game: drag and release a ball to topple block-and-alien structures across 5 levels, structures take damage and collapse, enemies die on hard impact or falling, stars 1-3 by shots left, ground static body, fixed camera, R to restart, juice (tweens, particles, sounds).

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `CRATE TOPPLER` | text | Title on the menu |
| `levels` | int | `5` | 1 to 5 | Levels in the game |
| `impact_threshold` | float | `3.5` | 1 to 10 | How hard a hit must be to break a crate (lower = fragile) |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Physics Assets — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
