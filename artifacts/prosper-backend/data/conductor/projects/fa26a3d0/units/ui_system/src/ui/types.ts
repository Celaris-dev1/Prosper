/**
 * Shared UI types and interfaces.
 * This module defines the data contracts between the UI system and the core gameplay.
 * It is intentionally decoupled from core_gameplay implementation details.
 */

/** Represents the current game state for UI rendering. */
export interface GameState {
  score: number;
  lives: number;
  level: number;
  coins: number;
  isPaused: boolean;
  isGameOver: boolean;
  playerName: string;
  /** Milliseconds since start or timestamp for HUD updates */
  elapsedTime: number;
}

/** UI navigation state */
export type Screen = 'mainMenu' | 'playing' | 'paused' | 'gameOver';

/** Base interface for all UI components */
export interface UIComponent {
  /** Render the component to the given container */
  render(container: HTMLElement): void;
  /** Clean up event listeners and DOM */
  destroy(): void;
}

/** Event payloads for UI events */
export interface UIEventMap {
  'startGame': void;
  'pauseGame': void;
  'resumeGame': void;
  'quitToMenu': void;
  'restartLevel': void;
  'nextLevel': void;
}

/** Simple typed event emitter for UI events */
export class UIEventEmitter {
  private listeners: { [K in keyof UIEventMap]?: Array<(payload: UIEventMap[K]) => void> } = {};

  on<K extends keyof UIEventMap>(event: K, callback: (payload: UIEventMap[K]) => void): void {
    if (!this.listeners[event]) {
      this.listeners[event] = [];
    }
    this.listeners[event]!.push(callback);
  }

  emit<K extends keyof UIEventMap>(event: K, payload: UIEventMap[K]): void {
    const callbacks = this.listeners[event];
    if (callbacks) {
      callbacks.forEach(cb => cb(payload));
    }
  }

  off<K extends keyof UIEventMap>(event: K, callback: (payload: UIEventMap[K]) => void): void {
    const callbacks = this.listeners[event];
    if (callbacks) {
      this.listeners[event] = callbacks.filter(cb => cb !== callback);
    }
  }
}

/** Sanitize a string to prevent XSS attacks */
export function sanitizeString(input: string): string {
  const div = document.createElement('div');
  div.textContent = input;
  return div.innerHTML;
}

/** Validate numeric input and clamp to safe range */
export function clampNumber(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max);
}

/** Format time as MM:SS */
export function formatTime(milliseconds: number): string {
  const totalSeconds = Math.floor(milliseconds / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
}

/** Format score with commas */
export function formatScore(score: number): string {
  return score.toLocaleString('en-US');
}