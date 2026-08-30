import { EventEmitter } from 'events';

/**
 * UI System for Snake Micro.
 * Handles HUD (score), menus (start, pause), and game-over screen.
 * Cleanly separated from game logic; consumes events from core_gameplay.
 */
export class UISystem {
  private container: HTMLElement;
  private scoreElement: HTMLElement;
  private startMenuElement: HTMLElement;
  private gameOverElement: HTMLElement;
  private pauseOverlayElement: HTMLElement;
  private startButton: HTMLButtonElement;
  private restartButton: HTMLButtonElement;
  private finalScoreElement: HTMLElement;
  private eventEmitter: EventEmitter;

  private isGameOver: boolean = false;
  private isPaused: boolean = false;
  private isStartMenuVisible: boolean = true;

  /**
   * @param containerId - ID of the DOM element that will contain the UI.
   */
  constructor(containerId: string) {
    this.container = document.getElementById(containerId);
    if (!this.container) {
      throw new Error(`Container element with id '${containerId}' not found.`);
    }
    this.eventEmitter = new EventEmitter();
    this.buildDOM();
    this.bindEvents();
  }

  /**
   * Builds all UI DOM elements inside the container.
   */
  private buildDOM(): void {
    // Score display
    this.scoreElement = document.createElement('div');
    this.scoreElement.className = 'snake-ui-score';
    this.scoreElement.textContent = 'Score: 0';
    this.container.appendChild(this.scoreElement);

    // Start menu overlay
    this.startMenuElement = document.createElement('div');
    this.startMenuElement.className = 'snake-ui-overlay';
    this.startMenuElement.innerHTML = `
      <h1>Snake Micro</h1>
      <p>Use arrow keys to move. Eat food to grow.</p>
      <button id="snake-start-btn">Start Game</button>
    `;
    this.container.appendChild(this.startMenuElement);

    // Game over overlay
    this.gameOverElement = document.createElement('div');
    this.gameOverElement.className = 'snake-ui-overlay';
    this.gameOverElement.style.display = 'none';
    this.gameOverElement.innerHTML = `
      <h2>Game Over</h2>
      <p id="snake-final-score">Final Score: 0</p>
      <button id="snake-restart-btn">Play Again</button>
    `;
    this.container.appendChild(this.gameOverElement);

    // Pause overlay
    this.pauseOverlayElement = document.createElement('div');
    this.pauseOverlayElement.className = 'snake-ui-overlay';
    this.pauseOverlayElement.style.display = 'none';
    this.pauseOverlayElement.innerHTML = '<p>Paused</p>';
    this.container.appendChild(this.pauseOverlayElement);

    // Cache buttons
    this.startButton = document.getElementById('snake-start-btn') as HTMLButtonElement;
    this.restartButton = document.getElementById('snake-restart-btn') as HTMLButtonElement;
    this.finalScoreElement = document.getElementById('snake-final-score') as HTMLElement;
  }

  /**
   * Binds event listeners to UI buttons.
   */
  private bindEvents(): void {
    this.startButton.addEventListener('click', () => {
      this.hideStartMenu();
      this.eventEmitter.emit('start');
    });

    this.restartButton.addEventListener('click', () => {
      this.hideGameOver();
      this.eventEmitter.emit('restart');
    });
  }

  /**
   * Subscribe to game events.
   * @param event - Event name: 'start', 'restart', 'score', 'gameover', 'pause', 'resume'.
   * @param callback - Callback function.
   */
  public on(event: string, callback: (...args: any[]) => void): void {
    this.eventEmitter.on(event, callback);
  }

  /**
   * Updates the score display.
   * @param score - New score value (non-negative integer).
   */
  public updateScore(score: number): void {
    if (!Number.isInteger(score) || score < 0) {
      throw new Error('Score must be a non-negative integer.');
    }
    this.scoreElement.textContent = `Score: ${score}`;
  }

  /**
   * Shows the start menu overlay.
   */
  public showStartMenu(): void {
    this.isStartMenuVisible = true;
    this.startMenuElement.style.display = 'flex';
    this.gameOverElement.style.display = 'none';
    this.pauseOverlayElement.style.display = 'none';
    this.isGameOver = false;
    this.isPaused = false;
  }

  /**
   * Hides the start menu overlay.
   */
  public hideStartMenu(): void {
    this.isStartMenuVisible = false;
    this.startMenuElement.style.display = 'none';
  }

  /**
   * Shows the game over overlay.
   * @param finalScore - Final score achieved.
   */
  public showGameOver(finalScore: number): void {
    this.isGameOver = true;
    this.finalScoreElement.textContent = `Final Score: ${finalScore}`;
    this.gameOverElement.style.display = 'flex';
    this.startMenuElement.style.display = 'none';
    this.pauseOverlayElement.style.display = 'none';
  }

  /**
   * Hides the game over overlay.
   */
  public hideGameOver(): void {
    this.isGameOver = false;
    this.gameOverElement.style.display = 'none';
  }

  /**
   * Shows the pause overlay.
   */
  public showPause(): void {
    this.isPaused = true;
    this.pauseOverlayElement.style.display = 'flex';
  }

  /**
   * Hides the pause overlay.
   */
  public hidePause(): void {
    this.isPaused = false;
    this.pauseOverlayElement.style.display = 'none';
  }

  /**
   * Cleans up event listeners and removes DOM elements.
   */
  public destroy(): void {
    this.startButton.removeEventListener('click', this.startButtonClickHandler);
    this.restartButton.removeEventListener('click', this.restartButtonClickHandler);
    this.container.removeChild(this.scoreElement);
    this.container.removeChild(this.startMenuElement);
    this.container.removeChild(this.gameOverElement);
    this.container.removeChild(this.pauseOverlayElement);
    this.eventEmitter.removeAllListeners();
  }

  // Store bound handlers for removal
  private startButtonClickHandler = (): void => {
    this.hideStartMenu();
    this.eventEmitter.emit('start');
  };

  private restartButtonClickHandler = (): void => {
    this.hideGameOver();
    this.eventEmitter.emit('restart');
  };
}

// Usage example:
/*
const ui = new UISystem('game-container');

// Subscribe to UI events
ui.on('start', () => {
  // Start the game loop
});
ui.on('restart', () => {
  // Reset and restart game
});

// Game logic updates UI
ui.updateScore(10);
ui.showGameOver(25);
ui.showPause();
ui.hidePause();
ui.destroy();
*/