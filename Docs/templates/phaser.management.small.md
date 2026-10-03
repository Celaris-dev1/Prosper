# Phaser idle tycoon template (small) — Tiny Tycoon

`phaser.management.small` · v1.0.2 · phaser · management · small

Idle/tycoon economy loop (family management) with Kenney tiny-town pixel art (CC0): earn coins by working the town, buy seven kinds of buildings with rising costs that draw themselves into the town, buy upgrades that multiply a building or your click, catch golden coins, expand the town for a permanent bonus, reach the goal to win; autosave in the browser. The economy is a pure module with a headless sim that proves the pacing. Knobs: goal, difficulty (cost growth), click power, accent colours.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `TINY TYCOON` | text | Title on the menu |
| `goal` | int | `5000000` | 10000 to 100000000 | Coins to earn to win |
| `difficulty` | choice | `normal` | easy / normal / hard | Building cost growth |
| `click_power` | int | `1` | 1 to 100 | Coins per click at the start |
| `accent` | string | `#ffd23f` | text | Accent colour |
| `accent2` | string | `#7ad66b` | text | Second accent colour |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)
- Kenney Tiny Town — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
