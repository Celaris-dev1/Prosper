import { ECONOMY, clampLives } from 'shared_constants/systems/constants/economy';

export interface LivesChangedEvent {
  before: number;
  after: number;
  delta: number;
  reason: string;
}

/**
 * Tracks the keep's remaining lives. Lives never go below 0 and never above
 * the configured maximum; reaching 0 signals defeat (hasLost).
 */
export class LivesManager {
  private lives: number;
  private readonly listeners: Array<(e: LivesChangedEvent) => void> = [];

  constructor(startingLives: number = ECONOMY.startingLives) {
    const v = Number.isFinite(startingLives) ? startingLives : ECONOMY.startingLives;
    this.lives = clampLives(Math.floor(v));
  }

  get current(): number {
    return this.lives;
  }

  get max(): number {
    return ECONOMY.maxLives;
  }

  get hasLost(): boolean {
    return this.lives <= 0;
  }

  onChange(listener: (e: LivesChangedEvent) => void): () => void {
    this.listeners.push(listener);
    return () => {
      const i = this.listeners.indexOf(listener);
      if (i >= 0) this.listeners.splice(i, 1);
    };
  }

  private emit(before: number, delta: number, reason: string): void {
    const event: LivesChangedEvent = { before, after: this.lives, delta, reason };
    for (const l of this.listeners) l(event);
  }

  /** Enemy reached the keep. */
  loseLives(count: number, reason: string = 'leak'): LivesChangedEvent | null {
    const n = Math.floor(Number.isFinite(count) ? count : 0);
    if (n <= 0) return null;
    const before = this.lives;
    this.lives = clampLives(before - n);
    const delta = this.lives - before;
    const event: LivesChangedEvent = { before, after: this.lives, delta, reason };
    this.emit(before, delta, reason);
    return event;
  }

  /** Bonus reward (e.g. wave-clear bonus). */
  gainLives(count: number, reason: string = 'bonus'): LivesChangedEvent | null {
    const n = Math.floor(Number.isFinite(count) ? count : 0);
    if (n <= 0) return null;
    const before = this.lives;
    this.lives = clampLives(before + n);
    const delta = this.lives - before;
    const event: LivesChangedEvent = { before, after: this.lives, delta, reason };
    this.emit(before, delta, reason);
    return event;
  }

  reset(startingLives: number = ECONOMY.startingLives): void {
    const v = Number.isFinite(startingLives) ? startingLives : ECONOMY.startingLives;
    this.lives = clampLives(Math.floor(v));
    this.emit(this.lives, 0, 'reset');
  }
}