import type { GameState } from './state';

type Listener = (state: GameState) => void;

/**
 * Central game state manager.
 * Holds score, remaining time, and game‑over flag.
 * Allows subscription to state changes.
 */
export interface GameState {
  score: number;
  timeRemaining: number;
  gameOver: boolean;
}

/**
 * Implements GameState with mutation methods and a simple observer pattern.
 */
class GameStateManager implements GameState {
  score: number = 0;
  timeRemaining: number = 60;
  gameOver: boolean = false;

  private listeners: Listener[] = [];

  /** Subscribe to state changes. */
  subscribe(listener: Listener): void {
    this.listeners.push(listener);
  }

  /** Internal notification helper. */
  private notify(): void {
    for (const listener of this.listeners) {
      listener(this);
    }
  }

  /** Add points to the score, validating input. */
  addPoints(points: number): void {
    if (!Number.isInteger(points) || points < 0) {
      throw new Error('Points must be a non‑negative integer');
    }
    const newScore = this.score + points;
    if (!Number.isFinite(newScore) || newScore < 0) {
      throw new Error('Score overflow or invalid result');
    }
    this.score = newScore;
    this.notify();
  }

  /**
   * Decrement the timer by a number of seconds.
   * Triggers game over when time reaches zero.
   */
  decrementTimer(deltaSeconds: number): void {
    if (typeof deltaSeconds !== 'number' || deltaSeconds < 0) {
      throw new Error('Delta must be a non‑negative number');
    }
    this.timeRemaining = Math.max(0, this.timeRemaining - deltaSeconds);
    if (this.timeRemaining === 0 && !this.gameOver) {
      this.gameOver = true;
    }
    this.notify();
  }

  /** Reset the entire state to its initial values. */
  reset(): void {
    this.score = 0;
    this.timeRemaining = 60;
    this.gameOver = false;
    this.notify();
  }
}

/** Export a singleton instance for the whole application to use. */
export const gameState = new GameStateManager();