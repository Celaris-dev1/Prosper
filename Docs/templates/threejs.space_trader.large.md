# three.js space trader template (large) — Starlane

`threejs.space_trader.large` · v1.0.1 · threejs · 3d:third_person_3d · large

Fly a freighter between four stations in a small star system and trade five goods whose prices drift, react to your own trades and differ by what each station makes or wants. Manage fuel (boost burns three times as much), hull (asteroid fields hurt) and a hold you can upgrade; pirates hunt you when the cargo is worth stealing and pay a bounty when shot down; reach the credit goal to win. The economy is a pure module proven by a headless trading bot (a good trader wins in about nine minutes, random trading and idling never do). Kenney CC0 ships, stations, asteroids and sounds; phone touch controls; trade screen is real DOM; gamepad, pause/settings and accessibility from the runtime; add-on host. Knobs: title, goal, difficulty, start credits, pirates on/off, market seed, accent colours. Add-ons (large): Every few minutes a named pirate captain, tougher and bigger than a raider, hunts you in open space with a bounty of 400 credits on its head; the warning is announced on screen and the radar shows it. Pirates keep paying their normal bounty.; Now and then something happens at a station: a mine strike makes ore scarce, a festival makes luxuries dear, a blockade pinches parts, a glut crashes tech prices. The news is announced on screen and the price shift holds for a couple of minutes, so a trader who reads it can make a killing.; Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **W / S**: throttle / brake
- **A D / LEFT RIGHT**: turn
- **SHIFT**: boost (burns 3x fuel)
- **SPACE**: fire at pirates
- **E**: dock at a station
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `STARLANE` | text | Title on the menu |
| `goal` | int | `6000` | 1000 to 50000 | Credits needed to win |
| `difficulty` | choice | `normal` | easy / normal / hard | Market margins (easy +25%, hard -20% with wilder prices) and pirate damage/frequency |
| `start_credits` | int | `500` | 100 to 5000 | Credits at the start |
| `pirates` | bool | `True` | text | Pirates hunt a loaded freighter |
| `seed` | int | `1` | 1 to 9999 | Market seed (the same seed gives the same prices) |
| `accent` | string | `#ffb347` | text | UI accent colour |
| `accent2` | string | `#6be3ff` | text | UI second colour |

## Add-ons

- `threejs.common_3d.perf_overlay` (included) — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.
- `threejs.space_trader.bounty_hunter` (included) — Every few minutes a named pirate captain, tougher and bigger than a raider, hunts you in open space with a bounty of 400 credits on its head; the warning is announced on screen and the radar shows it. Pirates keep paying their normal bounty.
- `threejs.space_trader.market_events` (included) — Now and then something happens at a station: a mine strike makes ore scarce, a festival makes luxuries dear, a blockade pinches parts, a glut crashes tech prices. The news is announced on screen and the price shift holds for a couple of minutes, so a trader who reads it can make a killing.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)
- Kenney Sci Fi Sounds — Kenney (www.kenney.nl)
- Kenney Space Kit — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
