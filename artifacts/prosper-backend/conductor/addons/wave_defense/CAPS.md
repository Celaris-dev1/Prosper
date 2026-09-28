# wave_defense — Capability & Event Vocabulary

This is the contract every glue of family `wave_defense` must provide.
Add-ons read capabilities via `host.cap('name')` and listen to events via
`host.on('event', fn)`. The glue provides capabilities in `setup()` **after**
the objects exist, and emits events from its update loop / callbacks.

---

## Capabilities (glue.provide)

| name | type | meaning |
|---|---|---|
| `scene` | `Phaser.Scene` | The active GameScene — use for tweens, timers, particles, graphics. (also host.scene) |
| `waypoints` | `{ x: number; y: number }[]` | Ordered path waypoints from enemy entry (index 0) to exit (last). |
| `enemies` | `Phaser.Physics.Arcade.Group` | Enemy sprite group — add children to spawn enemies on the path. |
| `pathSystem` | `PathSystem` | Tile grid: `getTileAt(x,y)`, `getBuildPads()`, `waypoints`, `renderMap()`. |
| `towerSystem` | `TowerSystem` | Towers & projectiles: `placeTower(type,gx,gy,x,y)`, `getTowerAt(gx,gy)`, `upgradeTower(t)`, `sellTower(t)`, `towers[]`, `projectiles`. |
| `waveSystem` | `WaveSystem` | Wave state: `currentWave`, `totalWaves`, `waveInProgress`, `startNextWave()`, `isWaveComplete()`, `enemiesSpawned`, `enemiesRemaining`. |
| `addGold` | `(n: number) => void` | Grant/take gold (negative values deduct). |
| `getGold` | `() => number` | Current gold. |
| `spendGold` | `(n: number) => boolean` | Deduct gold if affordable; returns success. |
| `startNextWave` | `() => void` | Start the next wave (updates internal state + HUD). |
| `setTotalWaves` | `(n: number) => void` | Override the wave count (for extra-waves add-ons). |
| `totalWaves` | `() => number` | Total waves in the current run (live; same value as `totalWaveCount`). |
| `waveNumber` | `() => number` | Current wave number (1-based; 0 = before first wave). |
| `totalWaveCount` | `() => number` | Total waves in the current run. |
| `isWaveInProgress` | `() => boolean` | Whether a wave is currently running. |
| `addScore` | `(n: number) => void` | Add to score (also on host.addScore). |
| `buildPads` | `() => Array<{ x: number; y: number; gx: number; gy: number }>` | All build-pad positions on the map. |
| `registerTowerType` | `(type: string, config: TowerOptions) => void` | Register a new placeable tower type (adds it to the build menu). |
| `selectTowerType` | `(type: string) => void` | Make a registered tower type the one the next build-pad click places. |
| `spawnEnemy` | `(kind: string, x: number, y: number, def: WaveConfig) => any` | Spawn a custom enemy at (x,y) with the given stats. |
| `gameOver` | `(won: boolean, message: string) => void` | End the run (win or lose). |
| `player` | `Phaser.Physics.Arcade.Sprite \| null` | The player avatar — `null` in pure tower-defense (no player movement). |

**WaveConfig**: `{ kind: string; count: number; health: number; speed: number }`
**WaveDefinition**: `{ enemies: WaveConfig[]; goldReward: number }`
**TowerOptions**: `{ range: number; fireRate: number; damage: number; cost: number; projectileSpeed: number; splash: boolean; slow: boolean; turretKey: string; projectileKey: string }`

> All capabilities are optional except `scene`, `waypoints`, `enemies`, `pathSystem`,
> `towerSystem`, `waveSystem`, `addGold`, `getGold`, `spendGold`, `startNextWave`,
> `setTotalWaves`, `addScore`, `buildPads`, `gameOver`. An add-on
> lists what it `needs`; the engine fails the build if any are missing.

---

## Events (glue.emit)

| event | args | emitted when |
|---|---|---|
| `wave_started` | `(wave: number, def: WaveDefinition)` | A wave begins spawning enemies. |
| `wave_cleared` | `(wave: number, reward: number)` | All enemies in a wave are dead/leaked; gold reward granted. |
| `enemy_killed` | `(enemy: any, kind: string, gold: number)` | An enemy dies (by tower fire). |
| `enemy_leaked` | `(enemy: any, kind: string)` | An enemy reaches the path exit. |
| `level_started` | `(level: number)` | A new level/map begins (if the game has multiple maps). |
| `level_complete` | `(level: number, won: boolean)` | Level ends (all waves cleared or lives hit 0). |
| `tower_placed` | `(tower: any, type: string, gx: number, gy: number)` | A tower is placed on a build pad. |
| `tower_upgraded` | `(tower: any, type: string, level: number)` | A tower is upgraded. |
| `tower_sold` | `(tower: any, type: string, refund: number)` | A tower is sold. |
| `gold_changed` | `(gold: number)` | Gold increases or decreases. |
| `lives_changed` | `(lives: number)` | Lives increase or decrease. |
| `game_started` | `()` | The first wave is about to begin (player may place initial towers). |

### Add-on-emitted events (not the family glue's job)

The base family has no notion of a boss, so the family glue never emits these.
The add-on that owns the concept emits them, so other add-ons can react:

| event | args | emitted when |
|---|---|---|
| `boss_spawned` | `(boss: any, wave: number)` | The `boss` add-on spawns a boss. |
| `boss_defeated` | `(wave: number)` | The boss's HP reaches 0. |

> `tower_upgraded` is emitted by *both* the glue (seed upgrade button) and the
> `tower_upgrades` add-on (its stat panel), so it appears only in the glue table.

---

## Notes for the glue writer

- Call `ctx.host.provide({ ...all needed caps... })` **once** in `setup()`, after the
  managers and HUD are created but before the first wave can start.
- Emit `game_started` once after setup (so add-ons can do pre-wave actions).
- Emit `wave_started` / `wave_cleared` from your wave-completion check in `tick()`.
- Emit `enemy_killed` / `enemy_leaked` from your wave system's kill / leak hooks.
- Emit `tower_placed` / `tower_upgraded` / `tower_sold` from your placement / upgrade / sell code.
- Emit `gold_changed` / `lives_changed` whenever those values change.
- With **no add-ons installed**, events must be silently no-ops (the host's emitter
  simply has no listeners) — zero observable change to gameplay.
