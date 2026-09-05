// Enemy archetype definitions and difficulty scaling for the Enemy AI unit.
// Pure data + pure functions: no Phaser dependency, fully unit-testable.

export interface EnemyStats {
  maxHp: number;
  speed: number;
  damage: number;
  attackRange: number;
  attackCooldownMs: number;
  aggroRadius: number;
  patrolRadius: number;
  xpReward: number;
  contactDamage: boolean;
}

export type AttackPattern = 'melee' | 'ranged' | 'charge';

export interface EnemyArchetype {
  id: string;
  name: string;
  color: number;
  size: number;
  baseStats: EnemyStats;
  attackPattern: AttackPattern;
  /** Multiplier applied to core stats per difficulty level above 1. */
  scalePerLevel: number;
}

export const ENEMY_ARCHETYPES: Record<string, EnemyArchetype> = {
  grunt: {
    id: 'grunt',
    name: 'Aether Grunt',
    color: 0x8a2be2,
    size: 16,
    baseStats: {
      maxHp: 40,
      speed: 90,
      damage: 8,
      attackRange: 28,
      attackCooldownMs: 900,
      aggroRadius: 220,
      patrolRadius: 120,
      xpReward: 10,
      contactDamage: false,
    },
    attackPattern: 'melee',
    scalePerLevel: 1.18,
  },
  brute: {
    id: 'brute',
    name: 'Rift Brute',
    color: 0xc0392b,
    size: 26,
    baseStats: {
      maxHp: 120,
      speed: 55,
      damage: 22,
      attackRange: 40,
      attackCooldownMs: 1500,
      aggroRadius: 260,
      patrolRadius: 100,
      xpReward: 30,
      contactDamage: true,
    },
    attackPattern: 'charge',
    scalePerLevel: 1.25,
  },
  stalker: {
    id: 'stalker',
    name: 'Void Stalker',
    color: 0x2ecc71,
    size: 13,
    baseStats: {
      maxHp: 28,
      speed: 150,
      damage: 6,
      attackRange: 24,
      attackCooldownMs: 650,
      aggroRadius: 300,
      patrolRadius: 160,
      xpReward: 15,
      contactDamage: false,
    },
    attackPattern: 'melee',
    scalePerLevel: 1.15,
  },
  shade: {
    id: 'shade',
    name: 'Shade Caster',
    color: 0x9b59b6,
    size: 18,
    baseStats: {
      maxHp: 55,
      speed: 70,
      damage: 14,
      attackRange: 180,
      attackCooldownMs: 1800,
      aggroRadius: 340,
      patrolRadius: 90,
      xpReward: 25,
      contactDamage: false,
    },
    attackPattern: 'ranged',
    scalePerLevel: 1.22,
  },
};

/**
 * Scale an archetype's base stats to a given difficulty level.
 * Level 1 returns the base stats unchanged.
 */
export function scaleStats(archetype: EnemyArchetype, level: number): EnemyStats {
  const safeLevel = Math.max(1, Math.floor(level));
  const factor = Math.pow(archetype.scalePerLevel, safeLevel - 1);
  const b = archetype.baseStats;
  return {
    maxHp: Math.round(b.maxHp * factor),
    speed: Math.round(b.speed * (1 + 0.04 * (safeLevel - 1))),
    damage: Math.round(b.damage * factor),
    attackRange: b.attackRange,
    attackCooldownMs: Math.max(250, Math.round(b.attackCooldownMs * Math.pow(0.96, safeLevel - 1))),
    aggroRadius: Math.round(b.aggroRadius * (1 + 0.06 * (safeLevel - 1))),
    patrolRadius: b.patrolRadius,
    xpReward: Math.round(b.xpReward * factor),
    contactDamage: b.contactDamage,
  };
}

/**
 * Look up an archetype by id. Throws on unknown ids so misconfiguration
 * fails fast instead of producing a broken enemy.
 */
export function getArchetype(id: string): EnemyArchetype {
  const archetype = ENEMY_ARCHETYPES[id];
  if (!archetype) {
    throw new Error(`Unknown enemy archetype: ${id}`);
  }
  return archetype;
}

export function getArchetypeIds(): string[] {
  return Object.keys(ENEMY_ARCHETYPES);
}