# arena_3d — Capability & Event Vocabulary (three.js arena shooter, `threejs.arena_3d.small`)

Add-ons for this template list `"templates": ["threejs.arena_3d.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...arena })`; common capabilities (`scene`, `toast`, `play`, `isPlaying`, ...) are in `../common_3d/CAPS.md`.

## Capabilities (arena)

| name | type | meaning |
|---|---|---|
| `player` | `PlayerController` | `position`, `health`, `shieldLeft` (seconds; the next hit is blocked), and the modifier API: `setMod(name, { cooldown, shots })` (cooldown is a multiplier, shots are extra barrels) and `clearMod(name)`. Use mods, never assign `cooldown` or `shots`, so add-ons do not overwrite each other. |
| `enemies` | `() => Drone[]` | The drones alive (live view). |
| `wave` | `() => number` | The current wave, from 1. |
| `maxHealth` | `number` | The player's full health. |
| `addScore` | `(n) => void` | Add to the score. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `wave` | `(n)` | wave `n` began |
| `kill` | `(position)` | the player destroyed a drone at `position` (a `Vector3`) |
| `hurt` | `(amount)` | the player lost health |
| `won` / `lost` | none | the game ended |
