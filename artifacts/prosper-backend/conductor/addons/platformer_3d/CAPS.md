# platformer_3d — Capability & Event Vocabulary (three.js platformer, `threejs.platformer_3d.small`)

Add-ons for this template list `"templates": ["threejs.platformer_3d.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...platformer })`; the common capabilities (`scene`, `uiRoot`, `toast`, `play`, `isPlaying`, ...) are in `../common_3d/CAPS.md`.

## Capabilities (platformer)

| name | type | meaning |
|---|---|---|
| `hero` | `Hero` | The player: `pos`, `vel` (Vector3), `onGround`, `coyote` (seconds of grace after leaving a ledge), `dead`, `complete`, `lives`, `coins`, `events` (push `['jump']` to get the jump sound). |
| `jumpSpeed` | `number` | The hero's normal jump velocity (`HERO.jump`). |
| `levelIndex` | `() => number` | Zero-based index of the current level. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `levelstart` | `(index)` | a level was loaded (timers restart) |
| `levelclear` | `(index, seconds)` | the hero reached the flag |
| `won` / `lost` | none | the game ended |
