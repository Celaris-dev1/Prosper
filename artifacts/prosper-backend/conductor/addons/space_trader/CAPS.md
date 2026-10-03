# space_trader — Capability & Event Vocabulary (three.js space trader, `threejs.space_trader.small`)

Add-ons for this template list `"templates": ["threejs.space_trader.small"]` in `addon.json`. The glue calls
`host.provide({ ...game.addonCaps(), ...trader })`; common capabilities (`scene`, `toast`, `play`, `isPlaying`, ...) are in `../common_3d/CAPS.md`.

## Capabilities (trader)

| name | type | meaning |
|---|---|---|
| `ship` | `Ship` | `pos` (Vector3), `heading`, `speed`. |
| `hold` | `Hold` | `credits`, `cargo` (good id to count), `fuel`, `hull` and their maxima. |
| `market` | `() => Market` | The live market (the glue replaces it on a new game, so always call it): `price(stationId, good)`, `book[stationId][good]` with a `shock` field an event may set (a price multiplier minus one, e.g. 0.4 is 40% dearer) and must clear again. |
| `stations` | `Station[]` | `{ def: { id, name, make, want }, pos }` for the four stations. |
| `pirates` | `() => Pirate[]` | The pirates alive. |
| `pirateSystem` | `Pirates` | `spawn(ship, n, { hp, scale, bounty, name })` makes a special pirate; `bounty` is paid in credits when it is shot down. |
| `isDocked` | `() => boolean` | True while the trade screen is open. |
| `addScore` | `(n) => void` | Add credits (the score is the credit count). |

## Events (glue.emit)

| event | args | when |
|---|---|---|
| `start` | none | a new game began |
| `dock` / `undock` | `(stationId)` | the ship docked / left |
| `trade` | `{ kind, good, n, gain?, profit? }` | the player bought or sold |
| `pirates` | none | the game spawned an ordinary pirate |
| `bounty` | `(credits)` | a pirate was shot down |
| `won` / `lost` | none | the game ended |
