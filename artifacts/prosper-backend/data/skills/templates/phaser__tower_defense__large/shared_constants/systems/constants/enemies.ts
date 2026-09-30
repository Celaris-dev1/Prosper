/**
 * Shared Constants & Balance Data — Enemy definitions.
 * Single source of truth for enemy stats. No other system may hardcode
 * hp, speed, bounty, or armor values.
 */

export type EnemyType =
  | 'green'
  | 'brown'
  | 'grey'
  | 'red'
  | 'tank_green'
  | 'tank_sand'
  | 'boss';

export interface EnemyStats {
  type: EnemyType;
  displayName: string;
  /** Texture key from the asset manifest. */
  texture: string;
  /** Maximum hit points. */
  hp: number;
  /** Movement speed along the path, px/s. */
  speed: number;
  /** Gold awarded on death. */
  bounty: number;
  /** Flat damage reduction per hit (armor). */
  armor: number;
  /** Lives removed from the keep when this enemy reaches the end. */
  damageToKeep: number;
  /** Random speed variance fraction (0 = uniform speed). */
  speedVariance: number;
  /** True only for the boss enemy. */
  isBoss: boolean;
}

export const ENEMIES: Record<EnemyType, EnemyStats> = {
  green: {
    type: 'green',
    displayName: 'Scout',
    texture: 'enemy_green',
    hp: 40,
    speed: 70,
    bounty: 6,
    armor: 0,
    damageToKeep: 1,
    speedVariance: 0.1,
    isBoss: false,
  },
  brown: {
    type: 'brown',
    displayName: 'Raider',
    texture: 'enemy_brown',
    hp: 70,
    speed: 58,
    bounty: 9,
    armor: 1,
    damageToKeep: 1,
    speedVariance: 0.12,
    isBoss: false,
  },
  grey: {
    type: 'grey',
    displayName: 'Soldier',
    texture: 'enemy_grey',
    hp: 120,
    speed: 48,
    bounty: 12,
    armor: 2,
    damageToKeep: 1,
    speedVariance: 0.08,
    isBoss: false,
  },
  red: {
    type: 'red',
    displayName: 'Berserker',
    texture: 'enemy_red',
    hp: 90,
    speed: 92,
    bounty: 14,
    armor: 0,
    damageToKeep: 2,
    speedVariance: 0.15,
    isBoss: false,
  },
  tank_green: {
    type: 'tank_green',
    displayName: 'Ironclad',
    texture: 'enemy_tank_green',
    hp: 260,
    speed: 34,
    bounty: 22,
    armor: 5,
    damageToKeep: 2,
    speedVariance: 0.05,
    isBoss: false,
  },
  tank_sand: {
    type: 'tank_sand',
    displayName: 'Sandstorm Tank',
    texture: 'enemy_tank_sand',
    hp: 380,
    speed: 30,
    bounty: 30,
    armor: 8,
    damageToKeep: 3,
    speedVariance: 0.05,
    isBoss: false,
  },
  boss: {
    type: 'boss',
    displayName: 'Warlord',
    texture: 'enemy_boss',
    hp: 2400,
    speed: 26,
    bounty: 250,
    armor: 12,
    damageToKeep: 10,
    speedVariance: 0,
    isBoss: true,
  },
};

export const ENEMY_TYPES: EnemyType[] = Object.keys(ENEMIES) as EnemyType[];

/** Validates enemy balance data; throws descriptive errors on malformed entries. */
export function validateEnemyData(): void {
  for (const type of ENEMY_TYPES) {
    const e = ENEMIES[type];
    if (!e) {
      throw new Error(`[constants/enemies] missing definition for enemy type '${type}'`);
    }
    if (e.type !== type) {
      throw new Error(`[constants/enemies] definition type mismatch for '${type}': got '${e.type}'`);
    }
    if (typeof e.displayName !== 'string' || e.displayName.length === 0) {
      throw new Error(`[constants/enemies] enemy '${type}' must have a non-empty displayName`);
    }
    if (typeof e.texture !== 'string' || e.texture.length === 0) {
      throw new Error(`[constants/enemies] enemy '${type}' must have a texture`);
    }
    if (!Number.isFinite(e.hp) || e.hp <= 0) {
      throw new Error(`[constants/enemies] enemy '${type}' hp must be a positive number, got ${e.hp}`);
    }
    if (!Number.isFinite(e.speed) || e.speed <= 0) {
      throw new Error(`[constants/enemies] enemy '${type}' speed must be a positive number, got ${e.speed}`);
    }
    if (!Number.isFinite(e.bounty) || e.bounty < 0) {
      throw new Error(`[constants/enemies] enemy '${type}' bounty must be non-negative, got ${e.bounty}`);
    }
    if (!Number.isFinite(e.armor) || e.armor < 0) {
      throw new Error(`[constants/enemies] enemy '${type}' armor must be non-negative, got ${e.armor}`);
    }
    if (!Number.isInteger(e.damageToKeep) || e.damageToKeep <= 0) {
      throw new Error(`[constants/enemies] enemy '${type}' damageToKeep must be a positive integer, got ${e.damageToKeep}`);
    }
    if (!Number.isFinite(e.speedVariance) || e.speedVariance < 0 || e.speedVariance >= 1) {
      throw new Error(`[constants/enemies] enemy '${type}' speedVariance must be in [0, 1), got ${e.speedVariance}`);
    }
    if (typeof e.isBoss !== 'boolean') {
      throw new Error(`[constants/enemies] enemy '${type}' isBoss must be a boolean`);
    }
  }
  const bossCount = ENEMY_TYPES.filter((t) => ENEMIES[t].isBoss).length;
  if (bossCount !== 1) {
    throw new Error(`[constants/enemies] exactly one boss enemy must exist, got ${bossCount}`);
  }
}

/** Alias used by the constants barrel so callers can validate a single domain by name. */
export const validateEnemies = validateEnemyData;