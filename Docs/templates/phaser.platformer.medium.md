# Phaser platformer template (medium) — Crystal Caverns

`phaser.platformer.medium` · v1.0.4 · phaser · side_view · medium

Hand-perfected three-level Kenney-asset platformer in the generated integration layout (systems.ts + glue.ts): surface -> cave -> lava fortress with per-level themes, score/crystals/lives carried between levels, double jump with coyote time and jump buffering, one-way and moving platforms (player carried), walker and flyer enemies with stomp/knockback/invulnerability, spikes, checkpoints with respawn, hearts, level-complete banner, styled menu and win/lose screens.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `CRYSTAL CAVERNS` | text | Title on the menu |
| `lives` | int | `5` | 1 to 9 | Lives at the start of a run |
| `stomp_points` | int | `100` | 10 to 500 | Points for stomping an enemy |
| `crystal_points` | int | `50` | 10 to 500 | Points for a crystal |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney New Platformer Pack — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
