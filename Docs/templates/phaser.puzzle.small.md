# Phaser match-3 template (small) — Gem Cascade

`phaser.puzzle.small` · v1.0.3 · phaser · grid_puzzle · small

Hand-perfected Kenney-asset 8x8 match-3 (family grid_puzzle): click-drag or click-click to swap adjacent tiles, automatic swap-back on no match, 3+ match clears with tween+particle puffs, gravity fall, column refill with cascade chains and a combo multiplier, levels 1-5 with a target score and a move limit, line of 4 makes a row/column blaster and L/T/5 makes a colour bomb, no starting matches plus shuffle when no legal move exists, 5s idle hint glow, six-colour gem tiles, score and moves-left HUD, win/lose screens and menu, Kenney match-3 + interface-sounds (CC0).

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `GEM CASCADE` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Moves allowed per level (easy +4, hard -3) |
| `levels` | int | `5` | 1 to 5 | Levels in the game |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Match-3 — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
