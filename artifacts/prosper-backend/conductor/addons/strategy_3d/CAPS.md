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
