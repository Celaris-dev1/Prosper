/**
 * EnemyAI: per-enemy turn brain. Each turn it telegraphs (publishes) the next
 * intent, then on the enemy's turn resolves EXACTLY the telegraphed intent —
 * the displayed intent always matches the resolved intent. Malformed patterns
 * fall back to a basic attack with a warning. No recursion anywhere.
 */

import {
  IntentPicker,
  IntentPatternEntry,
  PickedIntent,
  RngLike,
  SeededRng,
} from './IntentPicker';
import { BossPatterns, BossDefinition, BOSS_DEFINITION } from './BossPatterns';
import { EnemyFactory, EnemyInstance, EnemyDefinition } from './EnemyFactory';

export interface EnemyAction {
  kind: PickedIntent['kind'];
  value: number;
  label: string;
}

export interface EnemyTurnResult {
  action: EnemyAction;
  /** True when the resolved action differs from what was telegraphed (never, by contract). */
  mismatch: boolean;
  warnings: readonly string[];
}

export class EnemyAI {
  private picker: IntentPicker;
  private bossPatterns: BossPatterns;
  private factory: EnemyFactory;
  private warnings: string[] = [];
  private turnCount = 0;

  constructor(rng?: RngLike) {
    this.picker = new IntentPicker(rng ?? new SeededRng(Date.now() ^ 0x9e3779b9));
    this.bossPatterns = new BossPatterns();
    this.factory = new EnemyFactory();
  }

  getWarnings(): readonly string[] {
    return [
      ...this.warnings,
      ...this.picker.getWarnings(),
      ...this.bossPatterns.getWarnings(),
      ...this.factory.getWarnings(),
    ];
  }

  /** Create a scaled enemy for a battle index (delegates to factory). */
  createEnemy(def: EnemyDefinition | undefined | null, battleIndex: number): EnemyInstance {
    return this.factory.create(def, battleIndex);
  }

  createEnemyForBattle(battleIndex: number): EnemyInstance {
    return this.factory.createForBattle(battleIndex);
  }

  /**
   * Telegraph the enemy's next move. Called at the START of the player's turn
   * so the UI can display the intent icon. The result is stored and the same
   * object is returned by resolveTurn — guaranteeing consistency.
   */
  telegraphNextIntent(enemy: EnemyInstance): PickedIntent {
    this.warnings = [];
    if (!enemy || !Array.isArray(enemy.pattern)) {
      this.warnings.push('telegraphNextIntent: enemy has no pattern; using basic attack fallback.');
      enemy.telegraphedIntent = this.picker.pick([]);
      return enemy.telegraphedIntent;
    }
    if (enemy.isBoss) {
      const frac = enemy.maxHp > 0 ? enemy.hp / enemy.maxHp : 1;
      enemy.telegraphedIntent = this.bossPatterns.pickIntent(
        BOSS_DEFINITION,
        frac,
        (pattern) => this.picker.pick(pattern)
      );
    } else {
      enemy.telegraphedIntent = this.picker.pick(enemy.pattern);
    }
    return enemy.telegraphedIntent;
  }

  /**
   * Resolve the enemy's turn: returns EXACTLY the telegraphed intent.
   * Never re-rolls, never deviates. Advances the internal turn counter.
   */
  resolveTurn(enemy: EnemyInstance): EnemyTurnResult {
    this.turnCount += 1;
    const telegraphed = enemy?.telegraphedIntent;
    if (!telegraphed || typeof telegraphed.kind !== 'string') {
      this.warnings.push('resolveTurn: no telegraphed intent; using basic attack fallback.');
      const fallback = this.picker.pick([]);
      const action: EnemyAction = {
        kind: fallback.kind,
        value: fallback.value,
        label: fallback.label,
      };
      return { action, mismatch: true, warnings: this.getWarnings() };
    }
    const action: EnemyAction = {
      kind: telegraphed.kind,
      value: telegraphed.value,
      label: telegraphed.label,
    };
    return { action, mismatch: false, warnings: this.getWarnings() };
  }

  /** Convenience: telegraph then resolve in one call (still consistent). */
  takeTurn(enemy: EnemyInstance): EnemyTurnResult {
    this.telegraphNextIntent(enemy);
    return this.resolveTurn(enemy);
  }

  getTurnCount(): number {
    return this.turnCount;
  }
}