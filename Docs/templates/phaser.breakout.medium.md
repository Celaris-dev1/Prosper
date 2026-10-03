# Phaser brick-breaking template (medium) — Brick Break

`phaser.breakout.medium` · v1.0.2 · phaser · top_down_action · medium

Paddle-and-ball brick clearing with five hand-made levels of one-, two- and three-hit bricks, falling power-ups (wide paddle, multi-ball, slow ball, extra life), a combo multiplier, angle control from where the ball meets the paddle, particles, sounds and a score. The rules are a pure module with sub-stepped collisions (no tunnelling) proven by a headless sim in which a bot clears every level and an idle or sloppy player does not. Knobs: difficulty, lives, paddle width, levels, power-ups, title. Add-ons (medium): A small A11Y button with reduced motion (no camera shake or flash), high contrast and mute; the choices are saved and honour the system reduced-motion setting by default.; Unlocks achievements for first run, score milestones, a win and five runs, with a toast when one pops and the list saved on the device.; A seed that is the same for everyone each UTC day, a banner that says so, and the best score for today; games that read the seed play the same course for everyone.; Keeps the ten best scores on this device and shows the top five (with your rank) after every run.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `BRICK BREAK` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Ball speed (easy 0.85x, hard 1.2x) and lives (easy +2, hard -1) |
| `lives` | int | `3` | 1 to 9 | Lives at the start (before the difficulty adjustment) |
| `paddle_width` | int | `110` | 60 to 220 | Paddle width in pixels |
| `levels` | int | `5` | 1 to 5 | Levels in the game |
| `powerups` | bool | `True` | text | Falling power-ups on or off |
| `accent` | string | `#ffb347` | text | Accent colour |
| `accent2` | string | `#5ad1ff` | text | Second accent colour |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
