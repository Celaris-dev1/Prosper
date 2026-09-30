/**
 * Combat Logic Core — CombatState
 * Holds all mutable combat state and provides validated mutation helpers.
 * All HP/energy/block mutations are clamped; dead entities reject actions.
 */

export type CombatPhase = 'player_turn' | 'enemy_turn' | 'won' | 'lost';

export interface EntityCombatState {
  hp: number;
  maxHp: number;
  block: number;
  strength: number;
  isPlayer: boolean;
}

export interface CombatStateSnapshot {
  player: EntityCombatState;
  enemy: EntityCombatState;
  energy: number;
  turn: number;
  phase: CombatPhase;
}

export class CombatStateError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'CombatStateError';
  }
}

export class CombatState {
  public player: EntityCombatState;
  public enemy: EntityCombatState;
  public energy: number;
  public turn: number;
  public phase: CombatPhase;

  constructor(playerMaxHp: number, enemyMaxHp: number) {
    if (!Number.isFinite(playerMaxHp) || playerMaxHp <= 0) {
      throw new CombatStateError('playerMaxHp must be a positive number');
    }
    if (!Number.isFinite(enemyMaxHp) || enemyMaxHp <= 0) {
      throw new CombatStateError('enemyMaxHp must be a positive number');
    }
    this.player = { hp: playerMaxHp, maxHp: playerMaxHp, block: 0, strength: 0, isPlayer: true };
    this.enemy = { hp: enemyMaxHp, maxHp: enemyMaxHp, block: 0, strength: 0, isPlayer: false };
    this.energy = 0;
    this.turn = 0;
    this.phase = 'player_turn';
  }

  /** Returns true if the entity is dead (hp <= 0). */
  public isDead(entity: EntityCombatState): boolean {
    return entity.hp <= 0;
  }

  /** Returns true if either combatant is dead. */
  public combatOver(): boolean {
    return this.isDead(this.player) || this.isDead(this.enemy);
  }

  /**
   * Apply damage to a target. Block absorbs first (block overkill simply
   * zeroes block). HP clamps at 0. Returns actual HP damage dealt.
   */
  public applyDamage(target: EntityCombatState, amount: number): number {
    this.assertAlive(target);
    if (!Number.isFinite(amount) || amount < 0) {
      throw new CombatStateError('damage amount must be a non-negative number');
    }
    let remaining = amount;
    const absorbed = Math.min(target.block, remaining);
    target.block -= absorbed;
    remaining -= absorbed;
    const hpDamage = Math.min(target.hp, remaining);
    target.hp = Math.max(0, target.hp - remaining);
    return hpDamage;
  }

  /** Heal a target, capping at max HP. Returns actual HP restored. */
  public applyHeal(target: EntityCombatState, amount: number): number {
    this.assertAlive(target);
    if (!Number.isFinite(amount) || amount < 0) {
      throw new CombatStateError('heal amount must be a non-negative number');
    }
    const restored = Math.min(amount, target.maxHp - target.hp);
    target.hp += restored;
    return restored;
  }

  /** Add block to a target. */
  public addBlock(target: EntityCombatState, amount: number): void {
    this.assertAlive(target);
    if (!Number.isFinite(amount) || amount < 0) {
      throw new CombatStateError('block amount must be a non-negative number');
    }
    target.block += amount;
  }

  /** Add strength (permanent attack buff). */
  public addStrength(target: EntityCombatState, amount: number): void {
    this.assertAlive(target);
    if (!Number.isFinite(amount)) {
      throw new CombatStateError('strength amount must be a number');
    }
    target.strength += amount;
  }

  /** Spend energy; cannot go below 0. */
  public spendEnergy(amount: number): void {
    if (!Number.isFinite(amount) || amount < 0) {
      throw new CombatStateError('energy cost must be a non-negative number');
    }
    if (amount > this.energy) {
      throw new CombatStateError('not enough energy');
    }
    this.energy -= amount;
  }

  /** Grant energy (e.g. start of turn refresh). */
  public setEnergy(amount: number): void {
    if (!Number.isFinite(amount) || amount < 0) {
      throw new CombatStateError('energy must be a non-negative number');
    }
    this.energy = amount;
  }

  /** Block decays to zero (called at the owner's turn start). */
  public decayBlock(target: EntityCombatState): void {
    target.block = 0;
  }

  /** Dead entities reject further actions. */
  private assertAlive(entity: EntityCombatState): void {
    if (this.isDead(entity)) {
      throw new CombatStateError(
        `${entity.isPlayer ? 'player' : 'enemy'} is dead and cannot be targeted`
      );
    }
  }

  /**
   * Win/loss detection. Simultaneous lethal: if both died in the same
   * action, the ENEMY's death wins for the player.
   */
  public evaluateOutcome(): CombatPhase {
    if (this.isDead(this.enemy)) {
      this.phase = 'won';
    } else if (this.isDead(this.player)) {
      this.phase = 'lost';
    }
    return this.phase;
  }

  public snapshot(): CombatStateSnapshot {
    return {
      player: { ...this.player },
      enemy: { ...this.enemy },
      energy: this.energy,
      turn: this.turn,
      phase: this.phase,
    };
  }
}