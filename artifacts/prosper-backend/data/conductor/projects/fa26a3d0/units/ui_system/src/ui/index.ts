/**
 * UI Manager - central controller for all UI components.
 * Handles screen transitions and delegates game state updates.
 */
import { GameState, UIComponent, UIEventEmitter, Screen } from './types';
import { HUD } from './hud';
import { MainMenu, PauseMenu, GameOverScreen } from './menus';

export class UIManager {
  private container: HTMLElement;
  private eventEmitter: UIEventEmitter;
  private hud: HUD;
  private mainMenu: MainMenu;
  private pauseMenu: PauseMenu;
  private gameOverScreen: GameOverScreen;
  private currentScreen: Screen = 'mainMenu';
  private gameState: GameState = {
    score: 0,
    lives: 3,
    level: 1,
    coins: 0,
    isPaused: false,
    isGameOver: false,
    playerName: 'Player',
    elapsedTime: 0,
  };

  constructor(container: HTMLElement, eventEmitter: UIEventEmitter) {
    this.container = container;
    this.eventEmitter = eventEmitter;

    // Create HUD container (hidden initially)
    const hudContainer = document.createElement('div');
    hudContainer.id = 'hud-container';
    this.container.appendChild(hudContainer);
    this.hud = new HUD(hudContainer);
    this.hud.render();

    // Create menu containers
    const menuContainer = document.createElement('div');
    menuContainer.id = 'menu-container';
    this.container.appendChild(menuContainer);

    this.mainMenu = new MainMenu(menuContainer, this.eventEmitter);
    this.pauseMenu = new PauseMenu(menuContainer, this.eventEmitter);
    this.gameOverScreen = new GameOverScreen(menuContainer, this.eventEmitter);

    // Show initial screen
    this.showScreen('mainMenu');
  }

  /** Update the game state and refresh HUD */
  updateGameState(newState: Partial<GameState>): void {
    // Merge new state with existing
    this.gameState = { ...this.gameState, ...newState };
    // Update HUD only when playing
    if (this.currentScreen === 'playing') {
      this.hud.update(this.gameState);
    }
  }

  /** Switch to a specific screen */
  showScreen(screen: Screen): void {
    this.currentScreen = screen;

    // Hide all menus
    this.mainMenu.hide();
    this.pauseMenu.hide();
    this.gameOverScreen.hide();

    // Show appropriate UI
    switch (screen) {
      case 'mainMenu':
        this.mainMenu.show();
        break;
      case 'playing':
        // HUD is always visible; no menu shown
        this.hud.update(this.gameState);
        break;
      case 'paused':
        this.pauseMenu.show();
        break;
      case 'gameOver':
        this.gameOverScreen.setFinalScore(this.gameState.score);
        this.gameOverScreen.show();
        break;
      default:
        break;
    }
  }

  /** Clean up all components */
  destroy(): void {
    this.hud.destroy();
    this.mainMenu.destroy();
    this.pauseMenu.destroy();
    this.gameOverScreen.destroy();
    this.container.innerHTML = '';
  }
}

/*
 * Usage Example:
 * 
 * const root = document.getElementById('game-root');
 * const emitter = new UIEventEmitter();
 * const ui = new UIManager(root, emitter);
 * 
 * // Listen for UI events
 * emitter.on('startGame', () => {
 *   ui.showScreen('playing');
 *   // Start game loop...
 * });
 * 
 * emitter.on('pauseGame', () => ui.showScreen('paused'));
 * emitter.on('resumeGame', () => ui.showScreen('playing'));
 * emitter.on('quitToMenu', () => ui.showScreen('mainMenu'));
 * 
 * // Update game state
 * ui.updateGameState({ score: 100, lives: 2, coins: 5 });
 */