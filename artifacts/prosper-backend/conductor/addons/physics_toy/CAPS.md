# physics_toy — capability + event vocabulary

Family: aim-and-launch physics (slingshot hurls a projectile at block towers;
targets die on hard impact; levels clear when all targets are gone; shots are
limited; each level awards 1–3 stars). Coordinates: 960×540, ground top ≈ y510,
sling ≈ (180,430). `MatterImage = Phaser.Types.Physics.Matter.Image`.

## Shared shapes

```ts
interface BlockDef { x: number; y: number;
  piece: 'square' | 'plank' | 'plank_large' | 'post';
  material: 'wood' | 'stone' | 'glass'; angle?: number; }
interface EnemyDef { x: number; y: number;
  variant?: 'green' | 'pink' | 'beige' | 'blue'; }
interface LevelDef { blocks: BlockDef[]; enemies: EnemyDef[]; }
```

## Capabilities (glue provides all of these in setup)

| name | type | meaning |
|---|---|---|
| `scene` | `Phaser.Scene` | the GameScene; for own sprites/tweens/timers/colliders |
| `getLevels` | `() => LevelDef[]` | live level list (base + anything add-ons appended) |
| `addLevels` | `(levels: LevelDef[], shots?: number[]) => void` | append levels; `shots[i]` = shot budget (default 6) |
| `startLevel` | `(index: number) => void` | rebuild level `index` (clamped), reset its shots |
| `getLevelIndex` | `() => number` | current 0-based level |
| `getTotalLevels` | `() => number` | `getLevels().length` |
| `getShotsLeft` | `() => number` | shots remaining this level |
| `getProjectile` | `() => MatterImage \| null` | live slingshot projectile |
| `launchProjectile` | `(vx: number, vy: number) => void` | fire it (does not consume a shot) |
| `resetProjectile` | `() => void` | park a fresh projectile back on the sling |
| `getEnemies` | `() => MatterImage[]` | live targets (level + glue-spawned) |
| `getBlocks` | `() => MatterImage[]` | live tower blocks |
| `damageEnemy` | `(t: MatterImage, impulse: number) => boolean` | THE impact path (score+fx when lethal); true if killed |
| `damageBlock` | `(t: MatterImage, impulse: number) => boolean` | THE impact path for blocks; true if destroyed |
| `spawnEnemy` | `(x: number, y: number, variant?: string) => MatterImage \| null` | glue-owned target (counts for level clear, falls, collides) |
| `addScore` | `(n: number) => void` | score through the glue counter + HUD |

## Events (glue emits; add-ons listen)

| name | args | when |
|---|---|---|
| `level_started` | `(index: number, total: number)` | level built and shots reset |
| `shot_launched` | `(shotsLeft: number)` | player drag-released a shot |
| `enemy_killed` | `(target: MatterImage, scoreGain: number)` | a target died from impact |
| `block_destroyed` | `(target: MatterImage)` | a block broke apart |
| `level_cleared` | `(index: number, stars: number)` | all targets gone, bonus tallied |
| `game_over` | `(won: boolean, score: number)` | run ended (victory or out of shots) |

Notes for the glue writer: implement `damageEnemy`/`damageBlock` as the single
functions your own collision handler calls (kill threshold above the hit
threshold, score +200 per target, hit/break sounds, small camera shake on hard
block hits). `spawnEnemy` bodies must carry `isEnemy` data, label `'enemy'`,
count in your clear-check, and die (silently) when fallen out of the world.
