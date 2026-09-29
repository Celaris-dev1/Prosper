import Phaser from 'phaser';

export type EnemyKind = 'fighter' | 'scout' | 'heavy' | 'ufo';

export interface EnemyStats {
  health: number;
  speed: number;
  aggroRadius: number;
  fireScale: number;
}

export const ENEMY_STATS: Record<EnemyKind, EnemyStats> = {
  fighter: { health: 2, speed: 52, aggroRadius: 250, fireScale: 1 },
  scout: { health: 1, speed: 92, aggroRadius: 320, fireScale: 0.78 },
  heavy: { health: 5, speed: 34, aggroRadius: 210, fireScale: 1.35 },
  ufo: { health: 12, speed: 68, aggroRadius: 420, fireScale: 0.68 },
};

export const TEXTURE_BY_KIND: Record<EnemyKind, string> = {
  fighter: 'enemy_fighter',
  scout: 'enemy_scout',
  heavy: 'enemy_heavy',
  ufo: 'enemy_ufo',
};

export interface EnemyAIOptions {
  width: number;
  height: number;
  maxEnemies?: number;
  baseFireIntervalMs?: number;
  onShoot?: (enemy: Phaser.Physics.Arcade.Image, target: Phaser.GameObjects.GameObject) => void;
  onDestroyed?: (enemy: Phaser.Physics.Arcade.Image) => void;
}

export interface EnemySpawn {
  x: number;
  y: number;
  kind?: EnemyKind;
  health?: number;
}

export interface EnemyState {
  kind: EnemyKind;
  health: number;
  maxHealth: number;
  patrolOriginX: number;
  patrolOriginY: number;
  phase: number;
  nextShotAt: number;
  aggro: boolean;
}

export function clampFinite(value: number, min: number, max: number, fallback: number): number {
  if (!Number.isFinite(value)) return fallback;
  return Phaser.Math.Clamp(value, min, max);
}