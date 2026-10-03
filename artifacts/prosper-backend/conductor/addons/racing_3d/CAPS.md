# racing_3d — Capability & Event Vocabulary (three.js arcade racer, `threejs.racing_3d.small`)

Add-ons for this template list `"templates": ["threejs.racing_3d.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...racing })` once the cars exist; the common capabilities (`scene`, `camera`, `toast`,
`play`, `isPlaying`, ...) are described in `../common_3d/CAPS.md`.

## Capabilities (racing)

| name | type | meaning |
|---|---|---|
| `track` | `Track` | `track.pts` (array of `{x, z}` centre-line points), `track.nrm` (unit sideways normals), `track.N` (point count), `track.half` (half road width). |
| `player` | `Car` | The human's car: `pos` (Vector3), `heading` (radians), `vel`, `speed`, `boostLeft`, `lap`, `lapStart`. |
| `cars` | `Car[]` | Every car including the player (the same `Car` shape). |
| `racePhase` | `() => string` | `'count'`, `'racing'` or `'finished'`. |
| `rank` | `(car) => number` | Race position of a car, 1 is first. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `lap` | `(car, lapSeconds)` | a car completed a lap (any car; compare with `host.cap('player')`) |
| `won` / `lost` | none | the game ended |
