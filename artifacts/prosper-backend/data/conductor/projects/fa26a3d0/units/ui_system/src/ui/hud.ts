/**
 * HUD (Heads-Up Display) component.
 * Displays score, lives, coins, level, and timer.
 * Listens to GameState updates and re-renders efficiently.
 */
import { GameState, UIComponent, sanitizeString, formatTime, formatScore, clampNumber } from './types';

export class HUD implements UIComponent {
  private container: HTMLElement;
  private scoreElement: HTMLElement;
  private livesElement: HTMLElement;
  private coinsElement: HTMLElement;
  private levelElement: HTMLElement;
  private timerElement: HTMLElement;

  constructor(container: HTMLElement) {
    this.container = container;
    this.container.innerHTML = `
      <div class="hud" role="status" aria-live="polite">
        <div class="hud-score">Score: <span id="hud-score">0</span></div>
        <div class="hud-lives">Lives: <span id="hud-lives">3</span></div>
        <div class="hud-coins">Coins: <span id="hud-coins">0</span></div>
        <div class="hud-level">Level: <span id="hud-level">1</span></div>
        <div class="hud-timer">Time: <span id="hud-timer">00:00</span></div>
      </div>
    `;
    // Get references to inner elements
    const scoreSpan = this.container.querySelector('#hud-score');
    const livesSpan = this.container.querySelector('#hud-lives');
    const coinsSpan = this.container.querySelector('#hud-coins');
    const levelSpan = this.container.querySelector('#hud-level');
    const timerSpan = this.container.querySelector('#hud-timer');

    if (!scoreSpan || !livesSpan || !coinsSpan || !levelSpan || !timerSpan) {
      throw new Error('HUD elements not found in container');
    }
    this.scoreElement = scoreSpan as HTMLElement;
    this.livesElement = livesSpan as HTMLElement;
    this.coinsElement = coinsSpan as HTMLElement;
    this.levelElement = levelSpan as HTMLElement;
    this.timerElement = timerSpan as HTMLElement;
  }

  /** Update HUD with new game state */
  update(state: GameState): void {
    // Sanitize and clamp values to prevent injection and overflow
    const score = clampNumber(Math.floor(state.score), 0, 999999999);
    const lives = clampNumber(Math.floor(state.lives), 0, 99);
    const coins = clampNumber(Math.floor(state.coins), 0, 999999);
    const level = clampNumber(Math.floor(state.level), 1, 999);
    const time = clampNumber(state.elapsedTime, 0, Number.MAX_SAFE_INTEGER);

    this.scoreElement.textContent = formatScore(score);
    this.livesElement.textContent = lives.toString();
    this.coinsElement.textContent = coins.toString();
    this.levelElement.textContent = level.toString();
    this.timerElement.textContent = formatTime(time);
  }

  render(): void {
    // Already rendered in constructor; no-op for consistency
  }

  destroy(): void {
    this.container.innerHTML = '';
  }
}