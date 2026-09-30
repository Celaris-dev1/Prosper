import Phaser from 'phaser';
import { PLAYER } from './constants';

export type HealthState = 'alive' | 'invulnerable' | 'dead';

export interface HealthEvents {
  /** Fired when damage is actually applied (after invuln check). */
  onDamaged?: (remaining: number, sourceX: number, sourceY: number) => void;
  /** Fired when a hit is absorbed by invulnerability frames. */
  onInvulnBlocked?: () => void;
  /** Fired once when health reaches zero. */
  onDeath?: () => void;
}

/**
 * Hull integrity + invulnerability frames + knockback bookkeeping.
 * Pure state machine — no sprites; the controller applies visuals.
 */
export class PlayerHealth {
  private readonly scene: Phaser.Scene;
  private readonly events: HealthEvents;
  private hp: number;
  private state: HealthState = 'alive';
  private invulnUntil = 0;
  private lastBlinkToggle = 0;
  private blinkVisible = true;

  constructor(scene: Phaser.Scene, events: HealthEvents = {}) {
    this.scene = scene;
    this.events = events;
    this.hp = PLAYER.MAX_HEALTH;
  }

  get current(): number {
    return this.hp;
  }

  get fraction(): number {
    return this.hp / PLAYER.MAX_HEALTH;
  }

  get healthState(): HealthState {
    return this.state;
  }

  get isDead(): boolean {
    return this.state === 'dead';
  }

  get isInvulnerable(): boolean {
    return this.state === 'invulnerable' && this.scene.time.now < this.invulnUntil;
  }

  /** True when the blink alpha should be "visible" this frame. */
  get blinkVisibleNow(): boolean {
    return this.blinkVisible;
  }

  /**
   * Apply damage from a source position. Returns true if damage landed.
   * Starts invulnerability frames and reports knockback direction.
   */
  takeDamage(amount: number, sourceX: number, sourceY: number): boolean {
    if (this.state === 'dead') return false;
    const dmg = Number.isFinite(amount) ? Math.max(0, amount) : 0;
    if (dmg <= 0) return false;

    if (this.isInvulnerable) {
      this.events.onInvulnBlocked?.();
      return false;
    }

    this.hp = Math.max(0, this.hp - dmg);
    this.state = 'invulnerable';
    this.invulnUntil = this.scene.time.now + PLAYER.INVULN_MS;
    this.events.onDamaged?.(this.hp, sourceX, sourceY);

    if (this.hp <= 0) {
      this.state = 'dead';
      this.events.onDeath?.();
    }
    return true;
  }

  heal(amount: number): void {
    if (this.state === 'dead') return;
    const amt = Number.isFinite(amount) ? Math.max(0, amount) : 0;
    this.hp = Math.min(PLAYER.MAX_HEALTH, this.hp + amt);
  }

  /** Advance invulnerability blink timing. Call every frame. */
  update(): void {
    if (this.state === 'invulnerable') {
      const now = this.scene.time.now;
      if (now >= this.invulnUntil) {
        this.state = 'alive';
        this.blinkVisible = true;
      } else if (now - this.lastBlinkToggle >= PLAYER.INVULN_BLINK_MS) {
        this.lastBlinkToggle = now;
        this.blinkVisible = !this.blinkVisible;
      }
    }
  }

  /** Force death (e.g. arena hazard). */
  kill(): void {
    if (this.state === 'dead') return;
    this.hp = 0;
    this.state = 'dead';
    this.events.onDeath?.();
  }
}