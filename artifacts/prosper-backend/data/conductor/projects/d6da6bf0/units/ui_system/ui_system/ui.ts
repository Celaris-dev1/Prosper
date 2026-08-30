import { GameState } from '../core_gameplay/game';

/**
 * UI System - Manages all visual elements: HUD, menus, score display, game-over screen.
 * Cleanly separated from game logic; only reads game state via the GameState interface.
 */
export class UI {
  private root: HTMLElement;
  private scoreEl: HTMLElement;
  private menuEl: HTMLElement;
  private gameOverEl: HTMLElement;
  private startBtn: HTMLElement;
  private restartBtn: HTMLElement;
  private finalScoreEl: HTMLElement;
  private nameInput: HTMLInputElement;

  private gameState: GameState;

  constructor(root: HTMLElement, gameState: GameState) {
    this.root = root;
    this.gameState = gameState;

    // Build DOM structure (using template literal for clarity)
    root.innerHTML = `
      <div id="ui-hud">
        <span id="score">Score: 0</span>
      </div>
      <div id="ui-menu" class="overlay">
        <h1>Snake Micro v2</h1>
        <input type="text" id="player-name" placeholder="Enter name" maxlength="12" />
        <button id="start-btn">Start Game</button>
      </div>
      <div id="ui-gameover" class="overlay" style="display:none">
        <h2>Game Over</h2>
        <p>Final Score: <span id="final-score"></span></p>
        <button id="restart-btn">Play Again</button>
      </div>
    `;

    this.scoreEl = root.querySelector('#score')!;
    this.menuEl = root.querySelector('#ui-menu')!;
    this.gameOverEl = root.querySelector('#ui-gameover')!;
    this.startBtn = root.querySelector('#start-btn')!;
    this.restartBtn = root.querySelector('#restart-btn')!;
    this.finalScoreEl = root.querySelector('#final-score')!;
    this.nameInput = root.querySelector('#player-name')!;

    this.bindEvents();
  }

  /** Bind click and input events */
  private bindEvents(): void {
    this.startBtn.addEventListener('click', () => this.handleStart());
    this.restartBtn.addEventListener('click', () => this.handleRestart());
    this.nameInput.addEventListener('input', () => this.validateName());
  }

  /** Validate player name (sanitize and limit length) */
  private validateName(): void {
    // Remove any HTML tags and control characters
    this.nameInput.value = this.nameInput.value.replace(/[<>&"']/g, '').replace(/[\u0000-\u001F]/g, '');
    if (this.nameInput.value.length > 12) {
      this.nameInput.value = this.nameInput.value.slice(0, 12);
    }
  }

  /** Called when start button is clicked */
  private handleStart(): void {
    const name = this.nameInput.value.trim();
    if (!name) {
      this.nameInput.classList.add('error');
      return;
    }
    this.nameInput.classList.remove('error');
    // Notify game to start (via custom event or callback)
    this.gameState.startGame(name);
    this.menuEl.style.display = 'none';
    this.showHUD(true);
  }

  /** Called when restart button is clicked */
  private handleRestart(): void {
    this.gameOverEl.style.display = 'none';
    this.menuEl.style.display = 'flex';
    this.nameInput.value = '';
    this.showHUD(false);
  }

  /** Show/hide HUD elements */
  private showHUD(visible: boolean): void {
    this.scoreEl.parentElement!.style.display = visible ? 'block' : 'none';
  }

  /** Update score display */
  public updateScore(score: number): void {
    this.scoreEl.textContent = `Score: ${score}`;
  }

  /** Show game-over screen with final score */
  public showGameOver(finalScore: number): void {
    this.finalScoreEl.textContent = String(finalScore);
    this.gameOverEl.style.display = 'flex';
    this.showHUD(false);
  }

  /** Reset UI to initial state */
  public reset(): void {
    this.menuEl.style.display = 'flex';
    this.gameOverEl.style.display = 'none';
    this.showHUD(false);
    this.updateScore(0);
  }
}

/**
 * Usage example:
 * import { UI } from './ui_system/ui';
 * import { Game } from '../core_gameplay/game';
 * const game = new Game();
 * const ui = new UI(document.getElementById('app')!, game);
 * game.onScoreChange = (s) => ui.updateScore(s);
 * game.onGameOver = (s) => ui.showGameOver(s);
 * ui.reset();
 */