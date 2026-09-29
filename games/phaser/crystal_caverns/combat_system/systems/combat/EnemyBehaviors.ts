import { DEFAULT_COMBAT_TUNING } from './combatConfig.js';
import type { CombatTuning } from './combatConfig.js';

export interface EnemyBodyLike {
  enable?: boolean;
  velocity?: { x: number; y: number };
  blocked?: { left?: boolean; right?: boolean; up?: boolean; down?: boolean };
  setVelocityX?: (value: number) => unknown;
  setVelocity?: (x: number, y: number) => unknown;
}

export interface EnemyLike {
  active?: boolean;
  x: number;
  y: number;
  minX?: number;
  maxX?: number;
  minY?: number;
  maxY?: number;
  direction?: number;
  body?: EnemyBodyLike | null;
  setFlipX?: (value: boolean) => unknown;
}

export type EnemyBehavior = 'walker' | 'flyer';

export function updateWalker(
  enemy: EnemyLike,
  deltaMs: number,
  tuning: CombatTuning = DEFAULT_COMBAT_TUNING,
): boolean {
  if (!isLiveEnemy(enemy) || !Number.isFinite(deltaMs) || deltaMs < 0) return false;
  const body = enemy.body!;
  const direction = enemy.direction === -1 ? -1 : 1;
  const minX = finiteOr(enemy.minX, enemy.x - 128);
  const maxX = finiteOr(enemy.maxX, enemy.x + 128);
  let nextDirection = direction;

  if (enemy.x <= minX || body.blocked?.left) nextDirection = 1;
  else if (enemy.x >= maxX || body.blocked?.right) nextDirection = -1;

  body.setVelocityX?.(nextDirection * tuning.walkerSpeed);
  enemy.direction = nextDirection;
  enemy.setFlipX?.(nextDirection < 0);
  return true;
}

export function updateFlyer(
  enemy: EnemyLike,
  timeMs: number,
  tuning: CombatTuning = DEFAULT_COMBAT_TUNING,
): boolean {
  if (!isLiveEnemy(enemy) || !Number.isFinite(timeMs)) return false;
  const body = enemy.body!;
  const minY = finiteOr(enemy.minY, enemy.y - 36);
  const maxY = finiteOr(enemy.maxY, enemy.y + 36);
  const center = (minY + maxY) / 2;
  const amplitude = Math.max(1, (maxY - minY) / 2);
  const targetY = center + Math.sin(timeMs / 450) * amplitude;
  body.setVelocity?.(0, Math.max(-tuning.flyerSpeed, Math.min(tuning.flyerSpeed, (targetY - enemy.y) * 3)));
  return true;
}

export function isLiveEnemy(enemy: EnemyLike | null | undefined): enemy is EnemyLike & { body: EnemyBodyLike } {
  return Boolean(
    enemy &&
    enemy.active !== false &&
    Number.isFinite(enemy.x) &&
    Number.isFinite(enemy.y) &&
    enemy.body &&
    enemy.body.enable !== false,
  );
}

function finiteOr(value: number | undefined, fallback: number): number {
  return typeof value === 'number' && Number.isFinite(value) ? value : fallback;
}