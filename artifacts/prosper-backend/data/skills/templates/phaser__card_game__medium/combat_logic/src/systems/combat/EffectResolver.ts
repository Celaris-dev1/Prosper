/**
 * Combat Logic Core — EffectResolver
 * Applies card effects (attack / block / heal) to combat state with full
 * validation, clamping, and simultaneous-lethal handling.
 */

import { CombatState, EntityCombatState, CombatStateError } from './CombatState';

export type EffectKind = 'attack' | 'block' | 'heal';

export interface Effect {
  kind: EffectKind;
  value: number;
}

export interface EffectResult {
  kind: EffectKind;
  value: number;
  /** HP damage actually dealt (attacks only, after block). */
  damageDealt: number;
  /** HP actually restored (heals only, after max-HP cap). */
  healed: number;
  /** Block actually gained (block effects only). */
  blockGained: number;
  killedEnemy: boolean;
  playerDied: boolean;
}

export class EffectResolver {
  private state: CombatState;

  constructor(state: CombatState) {
    if (!state) {
      throw new Error('EffectResolver requires a CombatState');
    }
    this.state = state;
  }

  /**
   * Apply a player card effect against the enemy (attack) or the player
   * (block / heal). Player strength adds to attack damage. Returns a full
   * result summary including lethal flags. Simultaneous lethal is handled
   * by CombatState.evaluateOutcome (enemy death wins for the player).
   */
  public applyPlayerEffect(effect: Effect): EffectResult {
    this.validateEffect(effect);
    const player: EntityCombatState = this.state.player;
    if (player.hp <= 0) {
      throw new CombatStateError('player is dead and cannot act');
    }

    const result: EffectResult = {
      kind: effect.kind,
      value: effect.value,
      damageDealt: 0,
      healed: 0,
      blockGained: 0,
      killedEnemy: false,
      playerDied: false,
    };

    switch (effect.kind) {
      case 'attack': {
        const enemy: EntityCombatState = this.state.enemy;
        if (enemy.hp > 0) {
          const total = effect.value + player.strength;
          result.value = total;
          result.damageDealt = this.state.applyDamage(enemy, total);
          result.killedEnemy = enemy.hp <= 0;
        }
        break;
      }
      case 'block': {
        this.state.addBlock(player, effect.value);
        result.blockGained = effect.value;
        break;
      }
      case 'heal': {
        result.healed = this.state.applyHeal(player, effect.value);
        break;
      }
    }

    // Lethal check: if the player somehow died (e.g. future thorn effects),
    // record it. Enemy death is checked above.
    result.playerDied = player.hp <= 0;
    return result;
  }

  private validateEffect(effect: Effect): void {
    if (!effect || typeof effect.kind !== 'string') {
      throw new CombatStateError('effect must have a kind');
    }
    if (!Number.isFinite(effect.value) || effect.value < 0) {
      throw new CombatStateError('effect value must be a non-negative number');
    }
    if (effect.kind !== 'attack' && effect.kind !== 'block' && effect.kind !== 'heal') {
      throw new CombatStateError(`unknown effect kind: ${String(effect.kind)}`);
    }
  }
}