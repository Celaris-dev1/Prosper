import Phaser from 'phaser';
import { PLAYER_CONSTANTS, clampFinite } from './constants';

export type HealthState = 'alive' | 'invulnerable' | 'dead';

export interface DamageResult {
  applied: boolean;
  health: number;
  state: HealthState;
  died: boolean;
}

/**
 * Health, invulnerability frames, knockback impulse bookkeeping, and death
 * handling for the player. Pure state: the tank applies knockback to the
 * physics body; this class decides magnitudes and timing.
 */
export class PlayerHealth {
  private health = PLAYER_CONSTANTS.MAX_HEALTH;
  private state: HealthState = 'alive';
  private invulnerableUntil = 0;
  private lastDamageTime = 0;
  private knockbackX = 0;
  private knockbackY = 0;
  private destroyed = false;

  constructor(private readonly scene: Phaser.Scene) {}

  getHealth(): number { return this.health; }
  getMaxHealth(): number { return PLAYER_CONSTANTS.MAX_HEALTH; }
  getState(): HealthState { return this.state; }
  isInvulnerable(): boolean { return this.state === 'invulnerable' && this.scene.time.now < this.invulnerableUntil; }
  isDead(): boolean { return this.state === 'dead'; }
  isLowHealth(): boolean { return this.health <= PLAYER_CONSTANTS.LOW_HEALTH_THRESHOLD && !this.isDead(); }
  getKnockback(): { x: number; y: number } { return { x: this.knockbackX, y: this.knockbackY }; }

  /**
   * Apply damage from a hit at (sourceX, sourceY). Returns whether it was
   * applied (false during i-frames or when dead). Knockback direction points
   * away from the damage source.
   */
  takeDamage(amount: number, sourceX: number, sourceY: number, playerX: number, playerY: number): DamageResult {
    const dmg = clampFinite(amount, 0, this.health, 0);
    if (this.destroyed || this.state === 'dead' || dmg <= 0 || this.isInvulnerable()) {
      return { applied: false, health: this.health, state: this.state, died: false };
    }

    this.health = Math.max(0, this.health - dmg);
    this.lastDamageTime = this.scene.time.now;
    this.invulnerableUntil = this.lastDamageTime + PLAYER_CONSTANTS.INVULNERABILITY_MS;
    this.state = 'invulnerable';

    // Knockback away from the damage source.
    const dx = playerX - sourceX;
    const dy = playerY - sourceY;
    const len = Math.hypot(dx, dy);
    if (len > 0.001) {
      this.knockbackX = (dx / len) * PLAYER_CONSTANTS.KNOCKBACK_FORCE;
      this.knockbackY = (dy / len) * PLAYER_CONSTANTS.KNOCKBACK_FORCE;
    } else {
      this.knockbackX = 0;
      this.knockbackY = -PLAYER_CONSTANTS.KNOCKBACK_FORCE;
    }

    if (this.health <= 0) {
      this.state = 'dead';
      return { applied: true, health: 0, state: 'dead', died: true };
    }
    return { applied: true, health: this.health, state: this.state, died: false };
  }

  heal(amount: number): number {
    if (this.destroyed || this.state === 'dead') return this.health;
    const amt = clampFinite(amount, 0, PLAYER_CONSTANTS.MAX_HEALTH, 0);
    this.health = Math.min(PLAYER_CONSTANTS.MAX_HEALTH, this.health + amt);
    return this.health;
  }

  /** Per-frame tick: expire i-frames and decay knockback. */
  update(delta: number): void {
    if (this.destroyed || this.state === 'dead') {
      this.knockbackX = 0;
      this.knockbackY = 0;
      return;
    }
    const dt = clampFinite(delta, 0, 100) / 1000;
    if (this.state === 'invulnerable' && this.scene.time.now >= this.invulnerableUntil) {
      this.state = 'alive';
    }
    const decay = Math.pow(PLAYER_CONSTANTS.KNOCKBACK_DECAY, dt * 60);
    this.knockbackX *= decay;
    this.knockbackY *= decay;
    if (Math.abs(this.knockbackX) < 1) this.knockbackX = 0;
    if (Math.abs(this.knockbackY) < 1) this.knockbackY = 0;
  }

  /** Hard kill (e.g. arena hazard). Triggers death handling. */
  kill(): DamageResult {
    if (this.destroyed || this.state === 'dead') {
      return { applied: false, health: this.health, state: this.state, died: false };
    }
    this.health = 0;
    this.state = 'dead';
    return { applied: true, health: 0, state: 'dead', died: true };
  }

  reset(): void {
    this.health = PLAYER_CONSTANTS.MAX_HEALTH;
    this.state = 'alive';
    this.invulnerableUntil = 0;
    this.knockbackX = 0;
    this.knockbackY = 0;
  }

  destroy(): void {
    this.destroyed = true;
  }
}