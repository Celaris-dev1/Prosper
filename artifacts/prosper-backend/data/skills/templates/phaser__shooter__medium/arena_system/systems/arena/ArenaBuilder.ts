/**
 * ArenaBuilder — assembles the bounded top-down arena:
 *  - tiled floor from the catalog background textures,
 *  - validated wall colliders at the arena edges,
 *  - decorative hive nests at spawn points,
 *  - per-frame entity clamping with separation forces so enemies pressing
 *    the player against a wall cannot push them out of bounds.
 */
import Phaser from 'phaser';
import { ARENA, ARENA_TEXTURES } from './constants';
import { buildWallColliders, clampToArena, ColliderValidationResult } from './colliders';
import { buildHiveNests, computeSpawnPoints, SpawnPoint } from './spawn_points';

export interface ArenaBuilderOptions {
  worldWidth?: number;
  worldHeight?: number;
  wallThickness?: number;
  spawnPointCount?: number;
}

export interface ClampedEntity {
  x: number;
  y: number;
  body?: { radius?: number; halfWidth?: number; halfHeight?: number };
  setPosition?(x: number, y: number): void;
}

export class ArenaBuilder {
  readonly scene: Phaser.Scene;
  readonly worldWidth: number;
  readonly worldHeight: number;
  readonly walls: Phaser.Physics.Arcade.StaticGroup;
  readonly spawnPoints: SpawnPoint[];
  readonly nests: Phaser.GameObjects.Container;
  readonly validation: ColliderValidationResult;
  private floorLayer!: Phaser.GameObjects.Container;
  private clampedEntities: ClampedEntity[] = [];

  constructor(scene: Phaser.Scene, options: ArenaBuilderOptions = {}) {
    this.scene = scene;
    this.worldWidth = Math.max(512, Math.floor(options.worldWidth ?? ARENA.WORLD_WIDTH));
    this.worldHeight = Math.max(512, Math.floor(options.worldHeight ?? ARENA.WORLD_HEIGHT));

    // Keep the physics world matched to the arena size.
    this.scene.physics.world.setBounds(0, 0, this.worldWidth, this.worldHeight);

    this.buildFloor();

    // Wall colliders with startup validation + auto-repair of mismatches.
    const built = buildWallColliders(
      this.scene,
      this.worldWidth,
      this.worldHeight,
      options.wallThickness ?? ARENA.WALL_THICKNESS,
    );
    this.walls = built.walls;
    this.validation = built.result;

    this.spawnPoints = computeSpawnPoints(
      options.spawnPointCount ?? 8,
      this.worldWidth,
      this.worldHeight,
    );
    this.nests = buildHiveNests(this.scene, this.spawnPoints);
  }

  /** Tiled floor using the catalog background textures (checker of the two variants). */
  private buildFloor(): void {
    this.floorLayer = this.scene.add.container(0, 0);
    this.floorLayer.setDepth(0);
    this.floorLayer.setName('arena_floor');
    const tile = ARENA.TILE_SIZE;
    const cols = Math.ceil(this.worldWidth / tile);
    const rows = Math.ceil(this.worldHeight / tile);
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const key = (row + col) % 2 === 0 ? ARENA_TEXTURES.FLOOR : ARENA_TEXTURES.FLOOR_ALT;
        const img = this.scene.add.image(col * tile + tile / 2, row * tile + tile / 2, key);
        img.setDisplaySize(tile, tile);
        img.setDepth(0);
        this.floorLayer.add(img);
      }
    }
  }

  /** Registers an entity for the per-frame arena clamp pass. */
  registerClamped(entity: ClampedEntity): ClampedEntity {
    if (entity && typeof entity.x === 'number') this.clampedEntities.push(entity);
    return entity;
  }

  unregisterClamped(entity: ClampedEntity): void {
    const i = this.clampedEntities.indexOf(entity);
    if (i >= 0) this.clampedEntities.splice(i, 1);
  }

  /**
   * Per-frame pass: clamps every registered entity to the arena interior.
   * Called from the owning scene's update(). Entities pressed against a wall
   * by enemy pressure are held on the boundary (the separation pass in the
   * enemy AI resolves the pressure itself; this guarantees no escape).
   */
  update(_time: number, _delta: number): void {
    for (const e of this.clampedEntities) {
      if (!e || typeof e.x !== 'number' || typeof e.y !== 'number') continue;
      const radius = e.body?.radius ?? Math.max(e.body?.halfWidth ?? 16, e.body?.halfHeight ?? 16);
      const c = clampToArena(e.x, e.y, radius, this.worldWidth, this.worldHeight);
      if (c.x !== e.x || c.y !== e.y) {
        if (typeof e.setPosition === 'function') e.setPosition(c.x, c.y);
        else { e.x = c.x; e.y = c.y; }
      }
    }
  }

  /** Returns the spawn point nearest to a world position (for wave director). */
  nearestSpawnPoint(x: number, y: number): SpawnPoint {
    let best = this.spawnPoints[0];
    let bestD = Infinity;
    for (const p of this.spawnPoints) {
      const d = (p.x - x) ** 2 + (p.y - y) ** 2;
      if (d < bestD) { bestD = d; best = p; }
    }
    return best;
  }
}