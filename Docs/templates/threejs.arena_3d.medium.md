# three.js third-person arena template (medium) — Ion Arena

`threejs.arena_3d.medium` · v1.3.0 · threejs · 3d:arena_3d · medium

Third-person arena shooter in three.js on the shared runtime: neon arena with pillars, walls, fog, bloom and shadows; WASD relative to a chase camera, auto-aimed bolts, jump; homing drones in waves; phone touch controls (stick, FIRE, JUMP), gamepad, sound effects, pause/settings and accessibility from the runtime; add-on host; ?online=1 puts players in a server-authoritative room on the Celaris backend. Knobs: title, waves, difficulty, health, accent colours. Add-ons (medium): Destroyed drones sometimes drop a glowing pickup (more often in later waves): rapid fire, triple shot, a one-hit shield or a repair. Walk over it to take it; timed ones count down, a pickup left on the floor fades after twelve seconds.; Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## How to play

- **WASD / ARROWS**: move
- **E**: jump
- **SPACE / click**: fire (auto-aimed)
- **Q R or right-drag**: turn the camera
- **ESC**: pause

## Customisation knobs

Edit `asset_manifest/config.json` (the agent edits config, not code). Every knob below has a safe range.

| knob | type | default | range | what it does |
|---|---|---|---|---|
| `title` | string | `ION ARENA` | text | Title on the menu |
| `waves` | int | `5` | 1 to 12 | Waves to clear |
| `difficulty` | choice | `normal` | easy / normal / hard | Drone speed (easy 0.8x, hard 1.25x) and extra drone health on hard |
| `health` | int | `100` | 20 to 500 | Starting health |
| `accent` | string | `#35e0ff` | text | UI accent colour |
| `accent2` | string | `#ff2e9a` | text | UI second colour |

## Add-ons

- `threejs.arena_3d.power_ups` (included) — Destroyed drones sometimes drop a glowing pickup (more often in later waves): rapid fire, triple shot, a one-hit shield or a repair. Walk over it to take it; timed ones count down, a pickup left on the floor fades after twelve seconds.
- `threejs.common_3d.weather` (included) — Rain or snow falls around the camera in cycles, with the fog thickening while it falls; players who prefer reduced motion get the fog only.

## Credits and licences

Code: `LicenseRef-Proprietary`. Assets: CC0-1.0. Uncovered files: 0.

## CC0 1.0 Universal (CC0-1.0) — no attribution required; listed for transparency

- Kenney Interface Sounds — Kenney (www.kenney.nl)
- Kenney Sci Fi Sounds — Kenney (www.kenney.nl)

## Verification

Level `gated`, gate `play`, at 2026-10-03.

---
_Generated from `pack.json` by `python -m conductor.packs docs`; do not edit by hand._
