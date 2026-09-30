/**
 * Spawn points and decorative hive nests at the arena edges.
 * Pure geometry helpers + a scene-facing builder that renders nests with
 * real catalog textures (no placeholder shapes).
 */
import Phaser from 'phaser';
import { ARENA, ARENA_TEXTURES, SPAWN } from './constants';

export interface SpawnPoint {
  x: number;
  y: number;
  /** Outward direction enemies emerge toward (normalized). */
  dirX: number;
  dirY: number;
  index: number;
}

/**
 * Evenly distributes SPAWN_POINT_COUNT spawn points around the arena ring,
 * just inside the walls. Pure function.
 */
export function computeSpawnPoints(
  count: number = SPAWN.SPAWN_POINT_COUNT,
  worldWidth: number = ARENA.WORLD_WIDTH,
  worldHeight: number = ARENA.WORLD_HEIGHT,
): SpawnPoint[] {
  const n = Math.max(4, Math.floor(count));
  const inset = SPAWN.NEST_INSET;
  const points: SpawnPoint[] = [];
  const cx = worldWidth / 2;
  const cy = worldHeight / 2;
  for (let i = 0; i < n; i++) {
    const t = (i / n) * Math.PI * 2 - Math.PI / 2;
    // Elliptical ring just inside the walls.
    const rx = worldWidth / 2 - inset;
    const ry = worldHeight / 2 - inset;
    const x = cx + Math.cos(t) * rx;
    const y = cy + Math.sin(t) * ry;
    const len = Math.hypot(x - cx, y - cy) || 1;
    points.push({
      x: Phaser.Math.Clamp(x, inset, worldWidth - inset),
      y: Phaser.Math.Clamp(y, inset, worldHeight - inset),
      dirX: (cx - x) / len,
      dirY: (cy - y) / len,
      index: i,
    });
  }
  return points;
}

/**
 * Creates decorative hive nest sprites at each spawn point. Nests are
 * non-colliding dressings rendered from the catalog 'meteor_big' texture,
 * with a 'star_particle' glow on top.
 */
export function buildHiveNests(
  scene: Phaser.Scene,
  points: SpawnPoint[],
): Phaser.GameObjects.Container {
  const container = scene.add.container(0, 0);
  container.setDepth(1);
  container.setName('hive_nests');
  for (const p of points) {
    const nest = scene.add.image(p.x, p.y, ARENA_TEXTURES.NEST);
    nest.setDepth(1);
    nest.setScale(0.9);
    nest.setAlpha(0.85);
    nest.setData('spawnIndex', p.index);
    const glow = scene.add.image(p.x, p.y, ARENA_TEXTURES.STAR);
    glow.setDepth(1);
    glow.setScale(1.4);
    glow.setAlpha(0.35);
    glow.setBlendMode(Phaser.BlendModes.ADD);
    scene.tweens.add({
      targets: glow,
      alpha: { from: 0.2, to: 0.5 },
      scale: { from: 1.2, to: 1.7 },
      duration: 1400 + p.index * 120,
      yoyo: true,
      repeat: -1,
    });
    container.add([nest, glow]);
  }
  return container;
}