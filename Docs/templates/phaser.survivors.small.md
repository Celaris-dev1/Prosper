# Phaser survivor-arena template (small) — Last Light

`phaser.survivors.small` · v1.0.1 · phaser · top_down_action · small

Top-down auto-fire survivor arena: the hero shoots the nearest enemy on its own while you move, grunts, fast swarmers and tanks stream in from the edges, killed enemies drop XP gems, and every level pauses for a pick of one of three upgrades (damage, fire rate, extra barrels, speed, health, magnet, piercing, regeneration). Survive the clock to win. The rules are a pure module proven by a headless sim: a kiting bot with sensible picks wins most runs, standing still loses, hard is harder, and a level-up pauses the clock. Knobs: difficulty, run length in minutes, starting health, title.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `LAST LIGHT` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Enemy health, speed and damage (easy 0.8x, hard 1.25x) |
| `minutes` | float | `4` | 0.5 to 10 | Run length in minutes |
| `hp` | int | `100` | 20 to 500 | Starting health |
| `accent` | string | `#ffd166` | text | Accent colour |
| `accent2` | string | `#8ee3ff` | text | Second accent colour |

## Add-ons

- `phaser.common_phaser.accessibility` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — A small A11Y button with reduced motion (no camera shake or flash), high contrast and mute; the choices are saved and honour the system reduced-motion setting by default.
- `phaser.common_phaser.achievements` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — Unlocks achievements for first run, score milestones, a win and five runs, with a toast when one pops and the list saved on the device.
- `phaser.common_phaser.daily_challenge` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — A seed that is the same for everyone each UTC day, a banner that says so, and the best score for today; games that read the seed play the same course for everyone.
- `phaser.common_phaser.leaderboard` (can be added; compose a medium/large build with `python -m conductor.addons compose`) — Keeps the ten best scores on this device and shows the top five (with your rank) after every run.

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
