# three.js survival template (large) — Wilds Watch

`threejs.survival_coop_3d.large` · v1.0.3 · threejs · 3d:survival_coop_3d · large

Third-person survival in three.js on the shared runtime: gather wood and stone by chopping and mining, build a base on a grid (walls, campfires, spike traps), sharpen your axe, and hold a camp against zombies that rush it every night for as many nights as you choose. Day and night cycle with dusk and dawn lighting, a seeded world of Kenney CC0 survival-kit trees, rocks and props, a rigged survivor with swing and roll, zombies that path to the nearest target and chew through walls. Whole nights are simulated headless in tests. Knobs: nights, difficulty, day length, world seed, accent colours. ?online=1 shows other survivors and mirrors builds and harvests. Add-ons (large): Every third night is a blood moon: the horde is half as big again and every zombie is faster, announced at dusk. Surviving it pays a score bonus at dawn.; Every dawn a supply crate lands somewhere around the camp, marked by a tall beam of light; walk onto it for wood and stone, more each day. A crate nobody picked up is gone by dusk.; Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: move
- **SPACE / click**: swing: chop, mine, fight
- **1 / 2 / 3**: pick wall / campfire / trap
- **E**: build in front of you
- **X**: tear down (half refund)
- **4**: sharpen axe
- **SHIFT**: roll
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `WILDS WATCH` | text | Title on the menu |
| `nights` | int | `5` | 1 to 12 | Nights to survive |
| `difficulty` | choice | `normal` | easy / normal / hard | Zombie health and horde size |
| `day_length` | int | `100` | 40 to 300 | Seconds of daylight (nights are 60s) |
| `seed` | int | `0` | 0 to 999999 | 0 = random world; any other number gives the same world (and a shared one in co-op) |
| `accent` | string | `#ffb347` | text | UI accent colour |
| `accent2` | string | `#8bd36b` | text | UI second colour |

## Add-ons

- `threejs.common_3d.perf_overlay` (included) — Press F3 to show frames per second, draw calls and triangles, coloured against a budget, and publishes the numbers to the play gate.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Impact Sounds — Kenney (www.kenney.nl)
- Kenney Mini Characters — Kenney (www.kenney.nl)
- Kenney Rpg Audio — Kenney (www.kenney.nl)
- Kenney Survival Kit — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
