# Phaser card_game template (small) — Blade & Deck

`phaser.card_game.small` · v1.0.1 · phaser · turn_based · small

Hand-perfected Kenney-asset turn-based Slay-the-Spire-style card battler (family turn_based) in the generated integration layout (systems.ts + glue.ts): 5-card hand drawn from a 20-card deck, 3 energy per turn, suit-keyed effects (spades attack, clubs heavy attack, hearts heal, diamonds block) with rank-scaling strength, mouse + 1-5/Enter/E keyboard controls, 4 ascending fights ending in a boss, enemy intent display and turn-based AI, card play/draw/discard tweens, floating damage, screen shake, win (boss defeated) and lose (player HP to 0) conditions with best-score persistence, and a post-battle 1-of-3 reward draft.

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `BLADE & DECK` | text | Title on the menu |
| `enemy_turn_delay` | int | `1200` | 200 to 3000 | Milliseconds the enemy waits before acting |

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Boardgame Pack V2 — Kenney (www.kenney.nl)
- Boardgame pack V2 — Kenney (www.kenney.nl)
- Interface Sounds (1.0) — Kenney (www.kenney.nl)
- Playing Cards Pack — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
