# top_down_action — Add-on capability + event contract

The glue calls `ctx.host.provide({ ... })` once in `setup()`, after the player
ship, enemy manager and combat system exist. It calls `ctx.host.emit(event, ...)`
throughout update. Capabilities are stable objects the add-on reads with
`host.cap(name)`; the add-on never imports game classes.

## Capabilities

| name | type | meaning |
|---|---|---|
| `scene` | `Phaser.Scene` | the live game scene (add a sprite / tween / graphics here) |
| `width` / `height` | `number` | arena size in px |
| `player` | `Phaser.Physics.Arcade.Image` | the player ship sprite (`.x .y .active .body`) |
| `playerController` | `any` | `PlayerController` — has `.sprite`, `.speed`, `.takeDamage(ms)`, `.kill()` |
| `playerState` | `{ lives:number; wave:number; waveTotal:number; score:number; over:boolean; shielded:boolean; doubleShotUntil:number; invulnerableUntil:number }` | live run state (read-only copy) |
| `playerBounds` | `Phaser.Geom.Rectangle` | movement bounds for the player |
| `enemies` | `any` | `EnemyAI` — `.spawn({x,y,kind,health})`, `.spawnWave(r,c,sx,sy,sx,sy)`, `.damage(enemy,n)`, `.getEnemies()`, `.setDifficulty(n)`, `.setTarget(obj)` |
| `drops` | `Phaser.Physics.Arcade.Group` | pickup group the glue already fills; add-ons may `.create(x,y,key)` |
| `combat` | `any` | `CombatSystem` — `.playerProjectiles`, `.enemyProjectiles`, `.firePlayer(src)`, `.fireEnemy(x,y,aim)`, `.options`, `.playerDamage` |
| `playerProjectiles` | `Phaser.Physics.Arcade.Group` | player bullets (for spread / homing ownership) |
| `enemyProjectiles` | `Phaser.Physics.Arcade.Group` | enemy bullets (boss/mob fire lands here) |
| `addScore` | `(n:number)=>void` | score += n + HUD refresh |
| `hurtPlayer` | `(amount?:number)=>void` | run the glue's hurt path (lives / shield / invuln) |
| `healPlayer` | `(amount?:number)=>void` | restore a shield segment (clamped to 0..100) |
| `damageEnemy` | `(enemy:any, n?:number)=>boolean` | damage through the real path (returns destroyed?) |
| `startWave` | `()=>void` | advance to the next normal wave (glue.nextWave) |
| `startWaveAt` | `(n:number)=>void` | jump to wave n (clamp 1..waveTotal+extra) |
| `clearScreenEnemies` | `(damage?:number)=>number` | hurt every live enemy by `damage`; returns count killed |
| `setPlayerSpeed` | `(multiplier:number, ms?:number)=>void` | multiply player move speed for `ms` (0 = permanent) |
| `bosses` | `Phaser.Physics.Arcade.Group` | group the boss add-on's mothership lives in; the glue creates it and collides it with player bullets |
| `setEnemyDifficulty` | `(n:number)=>void` | scale enemy speed/health/fire rate for extra waves (`EnemyAI.setDifficulty`) |
| `enemySpawnBox` | `{x:number;y:number;w:number;h:number}` | top region where enemies drop in |
| `depths` | `{bg:number;enemy:number;pickup:number;bullet:number;effect:number;ui:number}` | z-order helpers |

## Events

| event | args | emitted when |
|---|---|---|
| `wave:start` | `(wave:number, total:number)` | a wave begins (after the banner) |
| `wave:clear` | `(wave:number)` | the last enemy of a wave dies |
| `enemy:killed` | `(enemy:any, kind:string, points:number)` | any enemy takes final damage |
| `enemy:spawned` | `(enemy:any, kind:string, x:number, y:number)` | an enemy is born |
| `player:hurt` | `(livesLeft:number)` | ship takes a real hit |
| `player:shield_break` | `()` | the absorb-shield is stripped |
| `powerup:drop` | `(x:number, y:number, key:string)` | a pickup spawns |
| `powerup:collected` | `(key:string)` | player grabs a pickup |
| `bomb:used` | `()` | a screen-clear bomb detonates |
| `boss:start` | `(bossId:string)` | the boss addon spawns the mothership |
| `boss:hit` | `(bossId:string, hpLeft:number, maxHp:number)` | boss takes damage |
| `boss:weak` | `(bossId:string)` | boss reaches its weak-point phase |
| `boss:defeated` | `(bossId:string, score:number)` | mothership HP reaches 0 |
| `sector:clear` | `()` | all waves done, run won |
| `game:over` | `(won:boolean, score:number)` | any ending (win or lose) |

## Option scaling convention

`addon.json` carries `options: { default, medium, large }`. The pipeline merges
`default` then `<scale>` and passes the result as `opts` to `install(host, opts)`.
Sizes use these keys; absent keys fall back to `default`.
