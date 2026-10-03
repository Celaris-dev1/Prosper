# common_phaser: capabilities for add-ons that fit any Phaser template

Add-ons in this folder list `templates` in `addon.json` only for templates whose glue provides these (see `addons_glue.ts` in the seed). They draw with DOM overlays and the scene's camera and sound, so they do not depend on a genre.

## Capabilities (glue.provide)

| name | type | meaning |
|---|---|---|
| `scene` | `Phaser.Scene` | The active GameScene (also `host.scene`). |
| `getScore` | `() => number` | The current score, live. |
| `title` | `string` | The game's title; used to keep each game's saved data apart. |

## Events (glue.emit)

| event | args | emitted when |
|---|---|---|
| `start` | | a run begins (GameScene created) |
| `won` | `(score: number)` | the run ended in a win |
| `lost` | `(score: number)` | the run ended in a loss |

## What the add-ons publish

- `window.__prosperDaily = { date, seed }`: a seed that is the same for everyone on the same UTC day. A game that wants a daily challenge builds its course or spawns from it instead of `Date.now()`.
- `window.__prosperA11y = { reducedMotion, highContrast, muted }`: the player's choices, kept in localStorage.
