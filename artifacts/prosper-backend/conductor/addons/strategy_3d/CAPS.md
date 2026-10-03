# strategy_3d — Capability & Event Vocabulary (three.js city builder)

This is the contract every glue of a `strategy_3d` city-builder template provides. Add-ons read
capabilities with `host.cap('name')` and listen to events with `host.on('event', fn)`. The glue calls
`host.provide({...})` once the objects exist and emits events from its update loop.

## Capabilities (glue.provide)

| name | type | meaning |
|---|---|---|
| `scene` | `THREE.Scene` | The game scene: add meshes here. |
| `sun` | `THREE.DirectionalLight` | The sun (colour and intensity can be animated). |
| `city` | `City` | The simulation: `res {wood, stone, food, coins}`, `pop`, `day`, `limit`, `goal`, `cells` (Map of `{q, r, t, b}`), `owned(id)`, `housing()`, `rates()`. |
| `assets` | `Assets` | `assets.model(name, { scale })` returns a clone of a loaded model. |
| `toWorld` | `(q, r) => { x, z }` | World position of a hex cell. |
| `refresh` | `() => void` | Redraw the board after an add-on changed `city.cells`. |
| `toast` | `(text) => void` | Short message in the middle of the screen. |
| `play` | `(sound, opts?) => void` | Play a named sound (`coin`, `deny`, `grow`, `build`, `confirm`). |
| `addScore` | `(n) => void` | Add to the score. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `day` | `(day)` | a day passed (after production) |
| `built` | `(id, q, r)` | the player built something |
| `demolished` | `(id, q, r)` | the player demolished something |
| `won` / `lost` | none | the game ended |

---

# strategy_3d — tower defense template (`threejs.strategy_3d.small`, Bastion Rush)

The tower-defense glue provides a different set of capabilities; add-ons for it list `"templates": ["threejs.strategy_3d.small"]` in `addon.json`.

## Capabilities (glue.provide)

| name | type | meaning |
|---|---|---|
| `waves` | `WaveSystem` (live view) | `waves.total` (waves in the game), `waves.index`, `waves.running`, `waves.enemies` (each `{ hp, dead, pos, hurt(dmg) }`), `waves.startNext()`. |
| `waveData` | `Array` | The shared wave table: each wave is `[[kind, count, secondsBetween], ...]` with kinds `scout`, `grunt`, `heavy`, `boss`. Pushing a wave adds one. |
| `isPlaying` | `() => boolean` | True while the game is in the `playing` state (not menu, paused or over). |
| `shake` | `(amount) => void` | Camera shake. |

(`scene`, `toast` and `play` are as in the city-builder section above.)

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began (the wave system exists now) |
| `wave` | `(index)` | a wave started |
| `cleared` | `(index)` | a wave was cleared |
| `kill` / `leak` | `(enemy)` | an enemy died / reached the crystal |
