# Phaser space shooter template (small) — Star Lancer

`phaser.shooter.small` · v1.0.3 · phaser · top_down_action · small

Hand-perfected Kenney-asset vertical space shooter (family top_down_action) in the generated integration layout (systems.ts + glue.ts): PlayerController ship held in the lower band with thruster, CombatSystem projectiles (added to their group before velocity is set), EnemyAI formations over 5 waves with a UFO boss, aimed enemy fire, splitting meteors, power-up drops (shield, double shot, star), 3 lives with invulnerability blink, order-safe overlap callbacks, score/wave/best HUD, scrolling starfield, styled menu and win/lose screens.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `STAR LANCER` | text | Title on the menu |
| `lives` | int | `3` | 1 to 9 | Lives at the start |
| `waves` | int | `5` | 1 to 5 | Waves to survive |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Space Shooter Remastered — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
