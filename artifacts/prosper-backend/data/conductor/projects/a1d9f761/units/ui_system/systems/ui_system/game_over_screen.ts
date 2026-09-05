import Phaser from 'phaser';
import { UI_EVENTS, UI_COLORS, UI_FONTS, UI_POSITIONS } from './constants';
import { uiEventBus } from './event_bus';

export class GameOverScreen {
  private scene: Phaser.Scene;
  private container: Phaser.GameObjects.Container;
  private scoreText: Phaser.GameObjects.Text;
  private coinsText: Phaser.GameObjects.Text;
  private distanceText: Phaser.GameObjects.Text;
  private isShown: boolean = false;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.container = this.scene.add.container(0, 0);
    this.container.setDepth(1000);
    this.container.setVisible(false);
    this.createBackground();
    this.createTexts();
    this.subscribeToEvents();
  }

  private createBackground(): void {
    const bg = this.scene.add.rectangle(
      this.scene.scale.width / 2,
      this.scene.scale.height / 2,
      this.scene.scale.width,
      this.scene.scale.height,
      UI_COLORS.GAME_OVER_BG
    ).setAlpha(0.8);
    this.container.add(bg);
  }

  private createTexts(): void {
    const title = this.scene.add.text(
      UI_POSITIONS.GAME_OVER_TITLE.x,
      UI_POSITIONS.GAME_OVER_TITLE.y,
      'GAME OVER',
      { fontFamily: UI_FONTS.GAME_OVER, fontSize: '64px', color: '#ff0000' }
    ).setOrigin(0.5);
    this.scoreText = this.scene.add.text(
      UI_POSITIONS.GAME_OVER_SCORE.x,
      UI_POSITIONS.GAME_OVER_SCORE.y,
      'Score: 0',
      { fontFamily: UI_FONTS.GAME_OVER, fontSize: '32px', color: '#ffffff' }
    ).setOrigin(0.5);
    this.coinsText = this.scene.add.text(
      UI_POSITIONS.GAME_OVER_COINS.x,
      UI_POSITIONS.GAME_OVER_COINS.y,
      'Coins: 0',
      { fontFamily: UI_FONTS.GAME_OVER, fontSize: '32px', color: '#ffffff' }
    ).setOrigin(0.5);
    this.distanceText = this.scene.add.text(
      UI_POSITIONS.GAME_OVER_DISTANCE.x,
      UI_POSITIONS.GAME_OVER_DISTANCE.y,
      'Distance: 0m',
      { fontFamily: UI_FONTS.GAME_OVER, fontSize: '32px', color: '#ffffff' }
    ).setOrigin(0.5);
    this.container.add([title, this.scoreText, this.coinsText, this.distanceText]);
  }

  private subscribeToEvents(): void {
    uiEventBus.on(UI_EVENTS.GAME_OVER, this.onGameOver, this);
  }

  private onGameOver(data: { score: number; coins: number; distance: number }): void {
    if (this.isShown) {
      // Edge case: multiple game over triggers, ignore subsequent ones
      return;
    }
    this.isShown = true;
    this.scoreText.setText(`Score: ${data.score}`);
    this.coinsText.setText(`Coins: ${data.coins}`);
    this.distanceText.setText(`Distance: ${data.distance}m`);
    this.container.setVisible(true);
  }

  destroy(): void {
    uiEventBus.off(UI_EVENTS.GAME_OVER, this.onGameOver, this);
    this.container.destroy();
  }
}