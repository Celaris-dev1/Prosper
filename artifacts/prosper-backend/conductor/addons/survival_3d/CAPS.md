# survival_3d — Capability & Event Vocabulary (three.js survival, `threejs.survival_coop_3d.small`)

Add-ons for this template list `"templates": ["threejs.survival_coop_3d.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...survival })`; common capabilities (`scene`, `toast`, `play`, `isPlaying`, ...) are in `../common_3d/CAPS.md`.

## Capabilities (survival)

| name | type | meaning |
|---|---|---|
| `me` | `Survivor` | The player: `pos`, `wood`, `stone`, `hp`, `heal(n)`, `dead`. |
| `nights` | `() => Nights` | The night director (live view): `zombies` (each `{ speed, pos, dead }`), `plan` (zombies planned for the current night). |
| `camp` | `{ x, z }` | The camp centre. |
| `addScore` | `(n) => void` | Add to the score. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `dusk` | `(night)` | night `night` (zero-based) began; the horde plan exists |
| `dawn` | `(night)` | night `night` ended and a new day began |
| `won` / `lost` | none | the game ended |
