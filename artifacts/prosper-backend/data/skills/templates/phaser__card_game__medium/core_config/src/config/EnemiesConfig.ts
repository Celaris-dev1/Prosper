/**
 * EnemiesConfig.ts — Crypt monster stats and intent patterns.
 */
import type { IntentType } from './GameConfig';

export interface EnemyIntent {
  readonly type: IntentType;
  /** Magnitude of the intent (damage, block, heal, or buff stacks). */
  readonly value: number;
}

export interface EnemyDefinition {
  readonly id: string;
  readonly name: string;
  readonly maxHp: number;
  readonly assetKey: string;
  /** Cyclic intent pattern telegraphed to the player. Must be non-empty. */
  readonly intentPattern: readonly EnemyIntent[];
  readonly isBoss: boolean;
}

export const ENEMY_DEFINITIONS: readonly EnemyDefinition[] = [
  {
    id: 'bone_rat',
    name: 'Bone Rat',
    maxHp: 22,
    assetKey: 'enemy_die',
    intentPattern: [
      { type: 'attack', value: 5 },
      { type: 'attack', value: 5 },
      { type: 'buff', value: 2 },
    ],
    isBoss: false,
  },
  {
    id: 'crypt_spider',
    name: 'Crypt Spider',
    maxHp: 30,
    assetKey: 'enemy_die',
    intentPattern: [
      { type: 'attack', value: 7 },
      { type: 'block', value: 6 },
      { type: 'attack', value: 9 },
    ],
    isBoss: false,
  },
  {
    id: 'grave_ghoul',
    name: 'Grave Ghoul',
    maxHp: 38,
    assetKey: 'enemy_die',
    intentPattern: [
      { type: 'attack', value: 8 },
      { type: 'heal', value: 6 },
      { type: 'attack', value: 11 },
      { type: 'buff', value: 3 },
    ],
    isBoss: false,
  },
  {
    id: 'crypt_lord',
    name: 'Crypt Lord',
    maxHp: 60,
    assetKey: 'enemy_die_boss',
    intentPattern: [
      { type: 'attack', value: 10 },
      { type: 'block', value: 8 },
      { type: 'buff', value: 4 },
      { type: 'attack', value: 16 },
      { type: 'heal', value: 10 },
    ],
    isBoss: true,
  },
];

export const ENEMY_INDEX: ReadonlyMap<string, EnemyDefinition> = (() => {
  const map = new Map<string, EnemyDefinition>();
  for (const enemy of ENEMY_DEFINITIONS) {
    map.set(enemy.id, enemy);
  }
  return map;
})();

export function getEnemyById(id: string): EnemyDefinition | undefined {
  return ENEMY_INDEX.get(id);
}

/** Ordered encounter ladder for a run: normal fights then the boss. */
export const ENCOUNTER_ORDER: readonly string[] = [
  'bone_rat',
  'crypt_spider',
  'grave_ghoul',
  'crypt_lord',
];