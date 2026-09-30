import Phaser from 'phaser';
import { Enemy, EnemyDefinition, EnemyKind, ENEMY_DEFINITIONS } from './Enemy';

export interface EnemyOverride {
  maxHealth?: number;
  armor?: number;
  speed?: number;
  bounty?: number;
  scale?: number;
  livesCost?: number;
  textureKey?: string;
}

export interface EnemySpawnEvents {
  onDeath?: (enemy: Enemy, bounty: number) => void;
  onBreach?: (enemy: Enemy, livesCost: number) => void;
}

/**
 * Creates Enemy instances from definitions, applying per-wave overrides
 * (health/speed scaling). Unknown kinds return null with a warning.
 */
export function createEnemy(
  scene: Phaser.Scene,
  waypoints: Phaser.Math.Vector2[],
  kind: string,
  override: EnemyOverride = {},
  startOffsetPx = 0,
  events: EnemySpawnEvents = {},
): Enemy | null {
  const base = ENEMY_DEFINITIONS[kind as EnemyKind];
  if (!base) {
    console.warn(`[EnemyFactory] Unknown enemy type "${kind}" — spawn skipped.`);
    return null;
  }
  const textureKey = override.textureKey && scene.textures.exists(override.textureKey)
    ? override.textureKey
    : base.textureKey;
  if (!scene.textures.exists(textureKey)) {
    console.warn(`[EnemyFactory] Texture "${textureKey}" missing for enemy "${kind}" — spawn skipped.`);
    return null;
  }
  const def: EnemyDefinition = {
    kind: base.kind,
    textureKey,
    maxHealth: clampPositive(override.maxHealth ?? base.maxHealth),
    armor: Math.max(0, override.armor ?? base.armor),
    speed: clampPositive(override.speed ?? base.speed),
    bounty: Math.max(0, Math.round(override.bounty ?? base.bounty)),
    scale: override.scale ?? base.scale,
    livesCost: Math.max(1, Math.round(override.livesCost ?? base.livesCost)),
  };
  return new Enemy(scene, waypoints, def, events, startOffsetPx);
}

function clampPositive(n: number): number {
  return Number.isFinite(n) && n > 0 ? n : 1;
}