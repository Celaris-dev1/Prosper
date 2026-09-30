// Tower stats: single source of truth. No gameplay code may hardcode these values.

export type TowerType = 'archer' | 'cannon' | 'frost';

export interface TowerTierStats {
  cost: number;
  damage: number;
  range: number;
  fireRate: number;      // shots per second
  projectileSpeed: number;
  splashRadius: number;  // 0 for single-target
  slowFactor: number;    // 1.0 = no slow; < 1 slows enemies
  sellRefundRatio: number;
}

export interface TowerDefinition {
  type: TowerType;
  name: string;
  textureKey: string;    // turret texture from asset manifest
  baseTextureKey: string;
  projectileKey: string;
  tiers: TowerTierStats[];
}

export const TOWER_TYPES: TowerType[] = ['archer', 'cannon', 'frost'];

export const TOWERS: Record<TowerType, TowerDefinition> = {
  archer: {
    type: 'archer',
    name: 'Archer Tower',
    textureKey: 'turret_gun',
    baseTextureKey: 'tower_base',
    projectileKey: 'projectile_bullet',
    tiers: [
      { cost: 70,  damage: 8,  range: 150, fireRate: 1.6, projectileSpeed: 420, splashRadius: 0,   slowFactor: 1.0,  sellRefundRatio: 0.7 },
      { cost: 60,  damage: 14, range: 165, fireRate: 1.8, projectileSpeed: 460, splashRadius: 0,   slowFactor: 1.0,  sellRefundRatio: 0.7 },
      { cost: 110, damage: 22, range: 180, fireRate: 2.0, projectileSpeed: 500, splashRadius: 0,   slowFactor: 1.0,  sellRefundRatio: 0.7 },
    ],
  },
  cannon: {
    type: 'cannon',
    name: 'Cannon Tower',
    textureKey: 'turret_cannon',
    baseTextureKey: 'tower_base',
    projectileKey: 'projectile_shell',
    tiers: [
      { cost: 120, damage: 26, range: 130, fireRate: 0.6, projectileSpeed: 300, splashRadius: 55,  slowFactor: 1.0,  sellRefundRatio: 0.7 },
      { cost: 100, damage: 44, range: 140, fireRate: 0.7, projectileSpeed: 320, splashRadius: 65,  slowFactor: 1.0,  sellRefundRatio: 0.7 },
      { cost: 180, damage: 72, range: 150, fireRate: 0.8, projectileSpeed: 340, splashRadius: 78,  slowFactor: 1.0,  sellRefundRatio: 0.7 },
    ],
  },
  frost: {
    type: 'frost',
    name: 'Frost Tower',
    textureKey: 'turret_frost',
    baseTextureKey: 'tower_base',
    projectileKey: 'projectile_bullet',
    tiers: [
      { cost: 90,  damage: 6,  range: 140, fireRate: 1.2, projectileSpeed: 380, splashRadius: 0,   slowFactor: 0.6,  sellRefundRatio: 0.7 },
      { cost: 80,  damage: 10, range: 150, fireRate: 1.4, projectileSpeed: 400, splashRadius: 0,   slowFactor: 0.55, sellRefundRatio: 0.7 },
      { cost: 140, damage: 16, range: 160, fireRate: 1.6, projectileSpeed: 420, splashRadius: 0,   slowFactor: 0.45, sellRefundRatio: 0.7 },
    ],
  },
};

export const MAX_TOWER_TIER: number = 3;

/** Validates tower balance data; throws descriptive errors on malformed entries. */
export function validateTowers(): void {
  for (const type of TOWER_TYPES) {
    const def = TOWERS[type];
    if (!def) {
      throw new Error(`[constants/towers] missing definition for tower type '${type}'`);
    }
    if (def.type !== type) {
      throw new Error(`[constants/towers] definition type mismatch for '${type}': got '${def.type}'`);
    }
    if (typeof def.name !== 'string' || def.name.length === 0) {
      throw new Error(`[constants/towers] tower '${type}' must have a non-empty name`);
    }
    if (typeof def.textureKey !== 'string' || def.textureKey.length === 0) {
      throw new Error(`[constants/towers] tower '${type}' must have a textureKey`);
    }
    if (typeof def.baseTextureKey !== 'string' || def.baseTextureKey.length === 0) {
      throw new Error(`[constants/towers] tower '${type}' must have a baseTextureKey`);
    }
    if (typeof def.projectileKey !== 'string' || def.projectileKey.length === 0) {
      throw new Error(`[constants/towers] tower '${type}' must have a projectileKey`);
    }
    if (!Array.isArray(def.tiers) || def.tiers.length !== MAX_TOWER_TIER) {
      throw new Error(`[constants/towers] tower '${type}' must have exactly ${MAX_TOWER_TIER} tiers`);
    }
    def.tiers.forEach((t, i) => {
      const label = `[constants/towers] ${type} tier ${i + 1}`;
      if (!Number.isFinite(t.cost) || t.cost <= 0) {
        throw new Error(`${label}: cost must be a positive number, got ${t.cost}`);
      }
      if (!Number.isFinite(t.damage) || t.damage <= 0) {
        throw new Error(`${label}: damage must be a positive number, got ${t.damage}`);
      }
      if (!Number.isFinite(t.range) || t.range <= 0) {
        throw new Error(`${label}: range must be a positive number, got ${t.range}`);
      }
      if (!Number.isFinite(t.fireRate) || t.fireRate <= 0) {
        throw new Error(`${label}: fireRate must be a positive number, got ${t.fireRate}`);
      }
      if (!Number.isFinite(t.projectileSpeed) || t.projectileSpeed <= 0) {
        throw new Error(`${label}: projectileSpeed must be a positive number, got ${t.projectileSpeed}`);
      }
      if (!Number.isFinite(t.splashRadius) || t.splashRadius < 0) {
        throw new Error(`${label}: splashRadius must be non-negative, got ${t.splashRadius}`);
      }
      if (!Number.isFinite(t.slowFactor) || t.slowFactor <= 0 || t.slowFactor > 1) {
        throw new Error(`${label}: slowFactor must be in (0, 1], got ${t.slowFactor}`);
      }
      if (!Number.isFinite(t.sellRefundRatio) || t.sellRefundRatio < 0 || t.sellRefundRatio > 1) {
        throw new Error(`${label}: sellRefundRatio must be in [0, 1], got ${t.sellRefundRatio}`);
      }
    });
  }
}