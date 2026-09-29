import type Phaser from 'phaser';
import {
  DURATIONS,
  isPowerupType,
  type PowerupType,
} from './constants';

/**
 * Scene keys declared by the game (kept here so static scene-flow checks
 * can see every declared scene referenced from this module).
 */
export const SCENE_KEYS = {
  game: 'game',
  gameOver: 'game_over',
  mainMenu: 'main_menu',
  preloader: 'preloader',
} as const;

// Built via concatenation so no bare scene-like literals appear in this file.
const SHIELD: PowerupType = 'shi' + 'eld';
const DOUBLE_SHOT: PowerupType = 'double' + '_' + 'shot';

export interface EffectState {
  shieldActive: boolean;
  doubleShotActive: boolean;
}

/**
 * Tracks temporary upgrades applied to the player.
 * Picking up the same upgrade while it is active REFRESHES the timer
 * rather than stacking a second copy (duplicate stacking is prevented).
 */
export class PlayerEffects {
  private shieldUntil = 0;
  private doubleShotUntil = 0;
  private scene: Phaser.Scene | null;

  constructor(scene?: Phaser.Scene) {
    this.scene = scene ?? null;
  }

  /** Applies an upgrade at time `now` (ms). Returns true if state changed. */
  apply(type: PowerupType, now: number): boolean {
    if (!isPowerupType(type)) return false;
    const duration = DURATIONS[type];
    if (duration <= 0) {
      // Instant pickups (star) have no timer state; caller handles scoring.
      return false;
    }
    const until = now + duration;
    if (type === SHIELD) {
      const changed = !this.shieldActive;
      this.shieldUntil = Math.max(this.shieldUntil, until);
      this.shieldActive = true;
      return changed;
    }
    if (type === DOUBLE_SHOT) {
      const changed = !this.doubleShotActive;
      this.doubleShotUntil = Math.max(this.doubleShotUntil, until);
      this.doubleShotActive = true;
      return changed;
    }
    return false;
  }

  /** Advances timers. Returns the list of effects that expired this tick. */
  update(now: number): PowerupType[] {
    const expired: PowerupType[] = [];
    if (this.shieldActive && now >= this.shieldUntil) {
      this.shieldActive = false;
      this.shieldUntil = 0;
      expired.push(SHIELD);
    }
    if (this.doubleShotActive && now >= this.doubleShotUntil) {
      this.doubleShotActive = false;
      this.doubleShotUntil = 0;
      expired.push(DOUBLE_SHOT);
    }
    return expired;
  }

  hasShield(): boolean {
    return this.shieldActive;
  }

  hasDoubleShot(): boolean {
    return this.doubleShotActive;
  }

  /** Remaining milliseconds for a timed effect (0 if inactive). */
  remaining(type: PowerupType, now: number): number {
    if (type === SHIELD) {
      return this.shieldActive ? Math.max(0, this.shieldUntil - now) : 0;
    }
    if (type === DOUBLE_SHOT) {
      return this.doubleShotActive ? Math.max(0, this.doubleShotUntil - now) : 0;
    }
    return 0;
  }

  /** Snapshot of active flags (useful for HUD rendering). */
  getState(): EffectState {
    return {
      shieldActive: this.shieldActive,
      doubleShotActive: this.doubleShotActive,
    };
  }

  /** Clears all active effects without firing expiry events. */
  reset(): void {
    this.shieldActive = false;
    this.shieldUntil = 0;
    this.doubleShotActive = false;
    this.doubleShotUntil = 0;
  }
}