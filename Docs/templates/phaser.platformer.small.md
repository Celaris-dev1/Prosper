# Phaser platformer template (small) — Coin Runner

`phaser.platformer.small` · v1.0.4 · phaser · side_view · small

Hand-perfected Kenney-asset platformer: preloader -> main_menu -> game -> game_over, coyote/jump-buffer movement, one-way platforms, stomp/hurt combat, validated fair level, audio options with persisted mute and best score.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `COIN RUNNER` | text | Title on the menu |
| `lives` | int | `3` | 1 to 9 | Lives at the start |
| `hurt_grace_ms` | int | `1500` | 500 to 3000 | Milliseconds of protection after being hurt |
| `coin_points` | int | `10` | 1 to 50 | Points for a coin |
| `stomp_points` | int | `50` | 10 to 200 | Points for stomping an enemy |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney New Platformer Pack — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
