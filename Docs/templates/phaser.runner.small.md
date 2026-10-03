# Phaser auto-runner template (small) — Dash Runner

`phaser.runner.small` · v1.0.4 · phaser · side_view · small

Side-scrolling auto-runner with a finish line: variable-height jump, a double jump, sliding under bars, blocks, spike rows and pits, coin arcs, shield pickups, a speed that ramps with distance, parallax hills, particles, sounds and a score. Obstacle spacing always leaves time to react, proven by a headless sim in which a well-timed bot clears every course on every difficulty and an idle, button-mashing or late player does not. Knobs: difficulty, lives, course length, shields, title.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `DASH RUNNER` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Run speed (easy 0.85x, hard 1.2x) and lives (easy +2, hard -1) |
| `lives` | int | `3` | 1 to 9 | Lives at the start |
| `course` | int | `1200` | 200 to 5000 | Course length in metres |
| `shields` | bool | `True` | text | Shield pickups appear on the course |
| `accent` | string | `#ffb347` | text | Accent colour |
| `accent2` | string | `#5ad1ff` | text | Second accent colour |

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
