# common_3d — capabilities for add-ons that work in any three.js template

Every three.js template calls `host.provide(game.addonCaps())` (a method of the shared runtime's `Game`), so an add-on that needs only these works in all of them. Add-ons in this folder list no `templates` in `addon.json`; they fit every `threejs.*` template.

## Capabilities (glue.provide, from `game.addonCaps()`)

| name | type | meaning |
|---|---|---|
| `game` | `Game` | The runtime game shell (`game.mode`, `game.t`, `game.score`). |
| `scene` | `THREE.Scene` | The scene: add meshes and particles here; `scene.fog` may be null. |
| `camera` | `THREE.PerspectiveCamera` | The camera; follow it with particles that must surround the player. |
| `renderer` | `THREE.WebGLRenderer` | The renderer (`renderer.info` has draw calls and triangles; `renderer.domElement` is the canvas). |
| `sun` | `THREE.DirectionalLight` | The sun, when the template made one with `game.addSun`. |
| `uiRoot` | `HTMLElement` | The root of the DOM UI; append overlays here. |
| `a11y` | `{ reducedMotion, largeText }` | The player's accessibility preferences: an add-on that moves a lot must respect `reducedMotion`. |
| `isPlaying` | `() => boolean` | True while the game is in the `playing` state. |
| `toast` | `(text) => void` | Short message in the middle of the screen. |
| `play` | `(sound, opts?) => void` | Play a named sound. |

## Events (glue.emit, through the runtime hooks)

| event | when |
|---|---|
| `start` | a new game began |
| `won` / `lost` | the game ended |

`runner.update(dt)` runs every fixed step while playing. Add-ons report live numbers through `report()`; they are published as `addons` in the play-gate state.
