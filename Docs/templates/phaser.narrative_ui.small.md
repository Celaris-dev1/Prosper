# Phaser branching story template (small) — Lighthouse Night

`phaser.narrative_ui.small` · v1.0.1 · phaser · narrative_ui · small

Choice-driven visual novel / detective story (family narrative_ui) with Kenney tiny-dungeon portraits (CC0): twenty-one scenes, trust, nerve and clues stats that gate choices, six endings from a perfect case to a wrong arrest, typewriter text with skip, numbered-key and click choices, locked choices that show what they need, autosave and score. The story engine is a pure module; a headless sim walks every path and proves every scene and ending is reachable with no dead ends. Knobs: difficulty (stat requirements), text speed, accent colours.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `LIGHTHOUSE NIGHT` | text | Title on the menu |
| `difficulty` | choice | `normal` | easy / normal / hard | Stat requirements on locked choices (easy asks one less, hard one more) |
| `text_speed` | int | `60` | 0 to 300 | Typewriter speed in characters per second (0 = instant) |
| `accent` | string | `#f2c46d` | text | Accent colour |
| `accent2` | string | `#7fb5ff` | text | Second accent colour |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0, LicenseRef-Generated. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Digital Audio — Kenney (www.kenney.nl)
- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Music Jingles — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)
- Kenney Tiny Dungeon — Kenney (www.kenney.nl)

## AI-generated (approved model) (LicenseRef-Generated) — no attribution required; listed for transparency

- Generated: sdxs-512

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
