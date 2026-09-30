import { DEFAULT_COMBAT_TUNING } from './combatConfig.js';
import type { CombatTuning } from './combatConfig.js';
import type { EnemyBehavior } from './EnemyBehaviors.js';

export interface EnemySpawnOptions {
  x: number;
  y: number;
  texture: string;
  behavior?: EnemyBehavior;
  minX?: number;
  maxX?: number;
  minY?: number;
  maxY?: number;
}

export interface EnemySpriteLike {
  x: number;
  y: number;
  active?: boolean;
  body?: { setSize?: (width: number, height: number) => unknown; setVelocityX?: (velocity: number) => unknown };
  setData?: (key: string, value: unknown) => unknown;
  setDepth?: (depth: number) => unknown;
  setScale?: (scale: number) => unknown;
}

export interface EnemyPhysicsFactory {
  physics: {
    add: {
      sprite: (x: number, y: number, texture: string) => EnemySpriteLike;
    };
  };
}

export class EnemyFactory {
  constructor(
    private readonly scene: EnemyPhysicsFactory,
    private readonly tuning: CombatTuning = DEFAULT_COMBAT_TUNING,
  ) {}

  create(options: EnemySpawnOptions): EnemySpriteLike {
    validateSpawn(options);
    const enemy = this.scene.physics.add.sprite(options.x, options.y, options.texture);
    if (!enemy || !enemy.body) throw new Error('Enemy sprite must have an Arcade Physics body');

    enemy.setScale?.(0.8);
    enemy.setDepth?.(8);
    enemy.body.setSize?.(48, 36);
    enemy.body.setVelocityX?.(options.behavior === 'flyer' ? 0 : -this.tuning.walkerSpeed);

    enemy.setData?.('combatType', options.behavior ?? 'walker');
    enemy.setData?.('minX', options.minX ?? options.x - 128);
    enemy.setData?.('maxX', options.maxX ?? options.x + 128);
    enemy.setData?.('minY', options.minY ?? options.y - 36);
    enemy.setData?.('maxY', options.maxY ?? options.y + 36);
    enemy.setData?.('direction', -1);
    enemy.setData?.('defeated', false);
    return enemy;
  }
}

function validateSpawn(options: EnemySpawnOptions): void {
  if (!options || !Number.isFinite(options.x) || !Number.isFinite(options.y)) {
    throw new TypeError('Enemy coordinates must be finite numbers');
  }
  if (typeof options.texture !== 'string' || !options.texture.trim()) {
    throw new TypeError('Enemy texture key is required');
  }
  for (const key of ['minX', 'maxX', 'minY', 'maxY'] as const) {
    const value = options[key];
    if (value !== undefined && !Number.isFinite(value)) throw new TypeError(`${key} must be finite`);
  }
  if (options.minX !== undefined && options.maxX !== undefined && options.minX > options.maxX) {
    throw new RangeError('minX cannot exceed maxX');
  }
  if (options.minY !== undefined && options.maxY !== undefined && options.minY > options.maxY) {
    throw new RangeError('minY cannot exceed maxY');
  }
}