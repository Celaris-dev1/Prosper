/**
 * EnemyFactory: builds enemy runtime instances from definitions, applying
 * per-battle-index difficulty scaling. Definitions are validated; malformed
 * definitions produce a basic crypt rat fallback with a warning.
 */

import {
  IntentPatternEntry,
  PickedIntent,
  BASIC_ATTACK_FALLBACK,
} from './IntentPicker';

export interface EnemyDefinition {
  id: string;
  name: string;
  maxHp: number;
  /** Base damage of its basic attack. */
  baseAttack: number;
  pattern: IntentPatternEntry[];
  isBoss?: boolean;
}

export interface EnemyInstance {
  id: string;
  name: string;
  hp: number;
  maxHp: number;
  baseAttack: number;
  pattern: IntentPatternEntry[];
  isBoss: boolean;
  /** Difficulty multiplier applied for the current battle index. */
  scale: number;
  /** The telegraphed (displayed) intent for the coming turn. */
  telegraphedIntent: PickedIntent;
}

/** Built-in crypt monster roster. */
export const ENEMY_DEFINITIONS: Record<string, EnemyDefinition> = {
  crypt_rat: {
    id: 'crypt_rat',
    name: 'Crypt Rat',
    maxHp: 24,
    baseAttack: 5,
    pattern: [
      { kind: 'attack', value: 5, weight: 3, label: 'Gnaw' },
      { kind: 'block', value: 4, weight: 1, label: 'Scurry' },
    ],
  },
  bone_archer: {
    id: 'bone_archer',
    name: 'Bone Archer',
    maxHp: 30,
    baseAttack: 7,
    pattern: [
      { kind: 'attack', value: 7, weight: 3, label: 'Barbed Arrow' },
      { kind: 'debuff', value: 2, weight: 1, label: 'Crippling Shot' },
      { kind: 'attack', value: 4, weight: 2, label: 'Quick Shot' },
    ],
  },
  grave_slime: {
    id: 'grave_slime',
    name: 'Grave Slime',
    maxHp: 38,
    baseAttack: 6,
    pattern: [
      { kind: 'attack', value: 6, weight: 2, label: 'Ooze Slam' },
      { kind: 'heal', value: 6, weight: 2, label: 'Absorb' },
      { kind: 'block', value: 5, weight: 1, label: 'Harden' },
    ],
  },
  wraith: {
    id: 'wraith',
    name: 'Crypt Wraith',
    maxHp: 44,
    baseAttack: 9,
    pattern: [
      { kind: 'attack', value: 9, weight: 3, label: 'Soul Rake' },
      { kind: 'debuff', value: 3, weight: 2, label: 'Chill Touch' },
      { kind: 'buff', value: 2, weight: 1, label: 'Phase' },
    ],
  },
};

const ROSTER_ORDER: string[] = ['crypt_rat', 'bone_archer', 'grave_slime', 'wraith'];

/** Difficulty scaling: +10% per battle index beyond the first, capped at 2x. */
export function scaleForBattleIndex(battleIndex: number): number {
  const idx = Number.isFinite(battleIndex) ? Math.max(0, Math.floor(battleIndex)) : 0;
  return Math.min(2, 1 + idx * 0.1);
}

export class EnemyFactory {
  private warnings: string[] = [];

  getWarnings(): readonly string[] {
    return [...this.warnings];
  }

  /** Build an instance from a definition (or a roster id), scaled by battle index. */
  create(def: EnemyDefinition | string | undefined | null, battleIndex: number): EnemyInstance {
    this.warnings = [];
    let definition: EnemyDefinition | undefined;
    if (typeof def === 'string') {
      definition = ENEMY_DEFINITIONS[def];
      if (!definition) {
        this.warnings.push(`EnemyFactory: unknown enemy id '${def}'; using crypt rat fallback.`);
      }
    } else if (def && typeof def === 'object') {
      definition = def as EnemyDefinition;
    }
    if (!definition) {
      definition = ENEMY_DEFINITIONS.crypt_rat;
    }
    if (
      !definition.id ||
      typeof definition.name !== 'string' ||
      !Number.isFinite(definition.maxHp) ||
      definition.maxHp <= 0 ||
      !Number.isFinite(definition.baseAttack) ||
      definition.baseAttack < 0 ||
      !Array.isArray(definition.pattern) ||
      definition.pattern.length === 0
    ) {
      this.warnings.push(`EnemyFactory: malformed definition '${definition.id ?? 'unknown'}'; using crypt rat fallback.`);
      definition = ENEMY_DEFINITIONS.crypt_rat;
    }
    const scale = scaleForBattleIndex(battleIndex);
    const maxHp = Math.round(definition.maxHp * scale);
    return {
      id: definition.id,
      name: definition.name,
      hp: maxHp,
      maxHp,
      baseAttack: Math.round(definition.baseAttack * scale),
      pattern: definition.pattern.map((p) => ({ ...p })),
      isBoss: definition.isBoss === true,
      scale,
      telegraphedIntent: { ...BASIC_ATTACK_FALLBACK },
    };
  }

  /** Pick a roster enemy appropriate for the battle index and build it. */
  createForBattle(battleIndex: number): EnemyInstance {
    const idx = Number.isFinite(battleIndex) ? Math.max(0, Math.floor(battleIndex)) : 0;
    const id = ROSTER_ORDER[idx % ROSTER_ORDER.length];
    return this.create(id, battleIndex);
  }
}