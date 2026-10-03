# Phaser dungeon crawler template (small) — Dungeon Delve

`phaser.adventure.small` · v1.0.4 · phaser · top_down_adventure · small

Hand-perfected Kenney-asset top-down Zelda-like dungeon crawler: WASD/arrow movement through 3 hand-made tile rooms, sword attack (Space/click) with swing arc, locked door + key mechanic, chest loot (coins/hearts), coin scoring, escalating enemy waves (slime/bat/skeleton) with chase/wander AI, 5-heart HUD, potion healing, stairs between floors, boss on floor 3, win after boss defeat, lose at 0 hearts, camera follow, arcade-physics wall collision.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `DUNGEON DELVE` | text | Title on the menu |
| `max_health` | int | `10` | 3 to 20 | Hearts the hero starts with |
| `potion_heal` | int | `2` | 1 to 10 | Health a potion restores |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Tiny Dungeon — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
