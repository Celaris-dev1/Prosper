/**
 * Main UI entry point for Snake Micro.
 * Initializes all UI components and binds them to the game instance.
 * Assumes the game instance implements the IGameEvents interface.
 */
import { HUD } from './hud';
import { Menu } from './menu';
import { GameOverScreen } from './gameover';

export interface IGameEvents {
  onScoreChange(callback: (score: number) => void): void;
  onGameOver(callback: (finalScore: number) => void): void;
  onGameStart(callback: () => void): void;
  onGameRestart(callback: () => void): void;
}

export class SnakeUI {
  private hud: HUD;
  private menu: Menu;
  private gameOverScreen: GameOverScreen;
  private game: IGameEvents;

  constructor(game: IGameEvents, container: HTMLElement) {
    this.game = game;
    this.hud = new HUD(container);
    this.menu = new Menu(container);
    this.gameOverScreen = new GameOverScreen(container);
    this.bindEvents();
    this.showMenu();
  }

  private bindEvents(): void {
    this.game.onScoreChange((score) => this.hud.updateScore(score));
    this.game.onGameOver((finalScore) => {
      this.hud.hide();
      this.menu.hide();
      this.gameOverScreen.show(finalScore);
    });
    this.game.onGameStart(() => {
      this.menu.hide();
      this.gameOverScreen.hide();
      this.hud.show();
    });
    this.game.onGameRestart(() => {
      this.gameOverScreen.hide();
      this.hud.show();
    });
  }

  private showMenu(): void {
    this.hud.hide();
    this.gameOverScreen.hide();
    this.menu.show();
  }

  public destroy(): void {
    this.hud.destroy();
    this.menu.destroy();
    this.gameOverScreen.destroy();
  }
}