---
name: prosper-3d-strategy-3d
description: Build and customise 3d strategy and economy games with Prosper's 3d:strategy_3d templates: which template to start from, its knobs, add-ons, and how the play gate judges it.
---

# 3d:strategy_3d (threejs)

3D strategy and economy: RTS, city builder, tycoon, tower defense viewed in 3D.

## Templates

| template | scale | verified | knobs |
|---|---|---|---|
| `threejs.city_builder.small` | small | gated | 8 |
| `threejs.strategy_3d.small` | small | gated | 8 |
| `threejs.city_builder.medium` | medium | gated | 8 |
| `threejs.strategy_3d.medium` | medium | gated | 8 |
| `threejs.city_builder.large` | large | gated | 8 |
| `threejs.strategy_3d.large` | large | gated | 8 |

**Start from `threejs.city_builder.small`**: it passes the real play gate. Bigger sizes are the same template with add-ons composed in, never a rewrite.

## Knobs

Change these in `asset_manifest/config.json`; each has a safe range and the gate is the check that a change still plays.

| knob | type | range | meaning | in |
|---|---|---|---|---|
| `accent` | string | text | Accent colour | city_builder.large, city_builder.medium, city_builder.small, strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `accent2` | string | text | Second accent colour | city_builder.large, city_builder.medium, city_builder.small, strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `day_length` | int | 1..10 | Seconds per day at 1x speed | city_builder.large, city_builder.medium, city_builder.small |
| `days` | int | 20..400 | Days before the game is lost | city_builder.large, city_builder.medium, city_builder.small |
| `difficulty` | choice | easy / normal / hard | Building costs, food eaten and starting stock | city_builder.large, city_builder.medium, city_builder.small, strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `goal` | int | 10..200 | Citizens needed to win | city_builder.large, city_builder.medium, city_builder.small |
| `lives` | int | 1..100 | Lives (before the difficulty multiplier) | strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `map` | choice | meadow / switchback / spiral | Which map to defend | strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `seed` | int | 1..99999 | Island seed (same seed, same island) | city_builder.large, city_builder.medium, city_builder.small |
| `start_gold` | int | 50..1000 | Gold at the start (before the difficulty multiplier) | strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `title` | string | text | Title on the menu | city_builder.large, city_builder.medium, city_builder.small, strategy_3d.large, strategy_3d.medium, strategy_3d.small |
| `waves` | int | 1..10 | Waves to survive | strategy_3d.large, strategy_3d.medium, strategy_3d.small |

## Add-ons

- `threejs.common_3d.perf_overlay` — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.
- `threejs.strategy_3d.airstrike` — Press B to call an airstrike that hits every enemy on the board for heavy damage, with a long cooldown, a ring of fire on each target and a toast when it is ready again.
- `threejs.strategy_3d.day_night` — The sun moves with the days: warm dawn, bright noon, orange dusk, dim blue night, with the sky tint following.
- `threejs.strategy_3d.extra_waves` — Adds five more, harder waves after the original ten, with a boss every third wave, so a strong defence has something left to fight.
- `threejs.strategy_3d.random_events` — Every few days something happens to the town: a bumper harvest, a storm, a travelling caravan or a fire, so a plan has to survive surprises.
- `threejs.strategy_3d.trade_ships` — Every ten days a merchant ship sails in from the sea, docks at the shore and pays coins that grow with the number of markets.

## How the play gate judges it

- The 3D play gate is state-based (software rendering runs at a few frames a second, so it never judges smoothness): the game reports `window.__prosper` through the pipeline-owned probe in `prosper/prosper-probe.js` (do not remove it).
- It needs: a booted scene with frames (`no-state` otherwise), more than a handful of colours on the canvas (`blank-render`), a menu that Enter/Space/click leaves (`no-start`), at least one object marked `userData.body = true` (`no-world`), and W/arrows/mouse that move a body or the camera (`no-response`).
- Console errors fail the gate (`game-error`); an add-on that throws at install is a real failure (the gate caught `day_night` reading a city that did not exist yet).
- Co-op runs through the Celaris relay with `?online=1`; every template mirrors its player actions as short string events.

## Rules that always apply

- Every asset needs a licence record (`licenses.json`); the commercial policy blocks non-commercial, custom and unknown licences.
- Re-run `python -m conductor.packs regress <id>` after any change; re-run `python -m conductor.packs migrate` and `validate`.

---
_Generated by `python -m conductor.packs skills`; do not edit by hand._
