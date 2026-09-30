/**
 * Combat Logic Core — IntentSystem
 * The enemy telegraphs its next intent at turn start; intent resolution
 * applies attack/block/buff effects when the enemy turn executes.
 */

import { CombatState, EntityCombatState } from './CombatState';

export type IntentKind = 'attack' | 'block' | 'buff' | 'unknown';

export interface Intent {
  kind: IntentKind;
  /** Attack damage (already includes strength at telegraph time). */
  value: number;
}

export interface IntentPatternEntry {
  kind: IntentKind;
  value: number;
}

export class IntentSystem {
  private state: CombatState;
  private pattern: IntentPatternEntry[];
  private patternIndex: number;
  private currentIntent: Intent | null;

  constructor(state: CombatState, pattern: IntentPatternEntry[]) {
    if (!state) {
      throw new Error('IntentSystem requires a CombatState');
    }
    if (!Array.isArray(pattern) || pattern.length === 0) {
      throw new Error('IntentSystem requires a non-empty intent pattern');
    }
    for (const entry of pattern) {
      if (!entry || typeof entry.kind !== 'string' || !Number.isFinite(entry.value) || entry.value < 0) {
        throw new Error('invalid intent pattern entry');
      }
    }
    this.state = state;
    this.pattern = pattern;
    this.patternIndex = 0;
    this.currentIntent = null;
  }

  /**
   * Telegraph the next intent (called at the start of the player's turn so
   * the UI can render it). Attack values snapshot the enemy's current
   * strength so the telegraph matches resolution.
   */
  public telegraphNextIntent(): Intent {
    const entry = this.pattern[this.patternIndex % this.pattern.length];
    const value = entry.kind === 'attack'
      ? entry.value + this.state.enemy.strength
      : entry.value;
    this.currentIntent = { kind: entry.kind, value };
    return this.currentIntent;
  }

  /** The currently telegraphed intent, or null before the first telegraph. */
  public getCurrentIntent(): Intent | null {
    return this.currentIntent;
  }

  /**
   * Resolve the telegraphed intent against the player. Returns a summary
   * of what happened. Advances the pattern. If no intent was telegraphed,
   * telegraphs and resolves one immediately.
   */
  public resolveIntent(): { kind: IntentKind; value: number; damageDealt: number } {
    const enemy: EntityCombatState = this.state.enemy;
    if (enemy.hp <= 0) {
      return { kind: 'unknown', value: 0, damageDealt: 0 };
    }
    if (!this.currentIntent) {
      this.telegraphNextIntent();
    }
    const intent = this.currentIntent as Intent;
    let damageDealt = 0;

    switch (intent.kind) {
      case 'attack': {
        if (this.state.player.hp > 0) {
          damageDealt = this.state.applyDamage(this.state.player, intent.value);
        }
        break;
      }
      case 'block': {
        this.state.addBlock(enemy, intent.value);
        break;
      }
      case 'buff': {
        this.state.addStrength(enemy, intent.value);
        break;
      }
      default:
        break;
    }

    this.patternIndex = (this.patternIndex + 1) % this.pattern.length;
    this.currentIntent = null;
    return { kind: intent.kind, value: intent.value, damageDealt };
  }
}