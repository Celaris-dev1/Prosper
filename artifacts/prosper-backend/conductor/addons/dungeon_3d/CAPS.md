# dungeon_3d — Capability & Event Vocabulary (three.js dungeon crawler, `threejs.third_person_3d.small`)

Add-ons for this template list `"templates": ["threejs.third_person_3d.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...dungeon })`; the common capabilities (`uiRoot`, `toast`, `play`, `isPlaying`, ...) are in `../common_3d/CAPS.md`.

## Capabilities (dungeon)

| name | type | meaning |
|---|---|---|
| `hero` | `Hero` | The player: `hp`, `coins`, `heal(n)`. |
| `enemies` | `() => Orc[]` | The orcs alive on this floor (live view): `speed`, `hp`, `maxHp`, `boss`, `dead`. |
| `floorIndex` | `() => number` | Zero-based index of the current floor. |
| `floors` | `number` | How many floors the game has (the last one has the boss). |
| `addScore` | `(n) => void` | Add to the score. |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `floor` | `(index)` | a floor was generated and the hero placed on it |
| `kill` | `(enemy)` | the player killed an enemy |
| `won` / `lost` | none | the game ended |
