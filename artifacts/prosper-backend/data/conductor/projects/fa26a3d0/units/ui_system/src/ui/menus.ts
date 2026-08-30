/**
 * Menu components: main menu, pause menu, and game over screen.
 * Each is a UIComponent that can be shown/hidden.
 */
import { UIComponent, UIEventEmitter, UIEventMap, sanitizeString, clampNumber } from './types';

/** Base class for menu screens */
abstract class BaseMenu implements UIComponent {
  protected container: HTMLElement;
  protected eventEmitter: UIEventEmitter;
  protected element: HTMLElement;

  constructor(container: HTMLElement, eventEmitter: UIEventEmitter) {
    this.container = container;
    this.eventEmitter = eventEmitter;
    this.element = document.createElement('div');
    this.element.className = 'menu';
    this.container.appendChild(this.element);
  }

  abstract render(): void;

  destroy(): void {
    this.element.remove();
  }

  /** Show the menu */
  show(): void {
    this.element.style.display = 'flex';
  }

  /** Hide the menu */
  hide(): void {
    this.element.style.display = 'none';
  }
}

/** Main menu with start button */
export class MainMenu extends BaseMenu {
  private startButton: HTMLButtonElement;

  constructor(container: HTMLElement, eventEmitter: UIEventEmitter) {
    super(container, eventEmitter);
    this.element.innerHTML = `
      <h1>Multiplayer L3 Test</h1>
      <button class="btn-start">Start Game</button>
      <p class="menu-info">Use arrow keys to move, space to jump.</p>
    `;
    const startBtn = this.element.querySelector('.btn-start');
    if (!startBtn) {
      throw new Error('Start button not found');
    }
    this.startButton = startBtn as HTMLButtonElement;
    this.startButton.addEventListener('click', () => {
      this.eventEmitter.emit('startGame', undefined);
    });
  }

  render(): void {
    // Already rendered in constructor
  }
}

/** Pause menu */
export class PauseMenu extends BaseMenu {
  private resumeButton: HTMLButtonElement;
  private quitButton: HTMLButtonElement;

  constructor(container: HTMLElement, eventEmitter: UIEventEmitter) {
    super(container, eventEmitter);
    this.element.innerHTML = `
      <h2>Paused</h2>
      <button class="btn-resume">Resume</button>
      <button class="btn-quit">Quit to Menu</button>
    `;
    const resumeBtn = this.element.querySelector('.btn-resume');
    const quitBtn = this.element.querySelector('.btn-quit');
    if (!resumeBtn || !quitBtn) {
      throw new Error('Pause buttons not found');
    }
    this.resumeButton = resumeBtn as HTMLButtonElement;
    this.quitButton = quitBtn as HTMLButtonElement;

    this.resumeButton.addEventListener('click', () => {
      this.eventEmitter.emit('resumeGame', undefined);
    });
    this.quitButton.addEventListener('click', () => {
      this.eventEmitter.emit('quitToMenu', undefined);
    });
  }

  render(): void {}
}

/** Game over screen */
export class GameOverScreen extends BaseMenu {
  private restartButton: HTMLButtonElement;
  private menuButton: HTMLButtonElement;
  private scoreDisplay: HTMLElement;

  constructor(container: HTMLElement, eventEmitter: UIEventEmitter) {
    super(container, eventEmitter);
    this.element.innerHTML = `
      <h2>Game Over</h2>
      <p class="final-score">Final Score: <span class="score-value">0</span></p>
      <button class="btn-restart">Restart Level</button>
      <button class="btn-menu">Main Menu</button>
    `;
    const restartBtn = this.element.querySelector('.btn-restart');
    const menuBtn = this.element.querySelector('.btn-menu');
    const scoreSpan = this.element.querySelector('.score-value');
    if (!restartBtn || !menuBtn || !scoreSpan) {
      throw new Error('Game over elements not found');
    }
    this.restartButton = restartBtn as HTMLButtonElement;
    this.menuButton = menuBtn as HTMLButtonElement;
    this.scoreDisplay = scoreSpan as HTMLElement;

    this.restartButton.addEventListener('click', () => {
      this.eventEmitter.emit('restartLevel', undefined);
    });
    this.menuButton.addEventListener('click', () => {
      this.eventEmitter.emit('quitToMenu', undefined);
    });
  }

  /** Set the final score to display */
  setFinalScore(score: number): void {
    const sanitized = sanitizeString(clampNumber(score, 0, 999999999).toString());
    this.scoreDisplay.textContent = sanitized;
  }

  render(): void {}
}