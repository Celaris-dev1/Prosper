# Phaser turn-based RPG battle template (small) — Dungeon Party

`phaser.rpg_battle.small` · v1.0.4 · phaser · turn_based · small

Party-of-three turn-based JRPG battles (family turn_based) with Kenney tiny-dungeon pixel art (CC0): knight, mage and cleric with two skills each, guard and shared potions, speed-ordered turns, targeting by click, burn and guard statuses, area attacks, eight encounters from slimes to a demon boss with a telegraphed heavy attack, XP and level-ups, a blessing to pick after every fight, damage numbers, bars, shake and sounds. The battle rules are a pure module with a headless sim in tests. Knobs: difficulty, encounters, potions, accent colour.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `DUNGEON PARTY` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Enemy health and damage |
| `encounters` | int | `8` | 1 to 8 | Fights in a run; the last one is always the boss |
| `potions` | int | `4` | 0 to 9 | Shared potions at the start |
| `accent` | string | `#ffcf5a` | text | Accent colour |
| `accent2` | string | `#ff6b6b` | text | Second colour (defeat) |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)
- Kenney Tiny Dungeon — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
