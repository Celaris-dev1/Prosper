import Phaser from 'phaser';
import { UI_EVENTS, UI_COLORS, UI_FONTS, UI_POSITIONS } from './constants';
import { uiEventBus } from './event_bus';

export class HUD {
  private scene: Phaser.Scene;
  private scoreText: Phaser.GameObjects.Text;
  private coinsText: Phaser.GameObjects.Text;
  private distanceText: Phaser.GameObjects.Text;
  private score: number = 0;
  private coins: number = 0;
  private distance: number = 0;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.createTextObjects();
    this.subscribeToEvents();
  }

  private createTextObjects(): void {
    this.scoreText = this.scene.add.text(
      UI_POSITIONS.HUD_SCORE.x,
      UI_POSITIONS.HUD_SCORE.y,
      `Score: ${this.score}`,
      { fontFamily: UI_FONTS.HUD, fontSize: '24px', color: '#ffffff' }
    );
    this.coinsText = this.scene.add.text(
      UI_POSITIONS.HUD_COINS.x,
      UI_POSITIONS.HUD_COINS.y,
      `Coins: ${this.coins}`,
      { fontFamily: UI_FONTS.HUD, fontSize: '24px', color: '#ffffff' }
    );
    this.distanceText = this.scene.add.text(
      UI_POSITIONS.HUD_DISTANCE.x,
      UI_POSITIONS.HUD_DISTANCE.y,
      `Distance: ${this.distance}m`,
      { fontFamily: UI_FONTS.HUD, fontSize: '24px', color: '#ffffff' }
    );
  }

  private subscribeToEvents(): void {
    uiEventBus.on(UI_EVENTS.SCORE_UPDATED, this.onScoreUpdated, this);
    uiEventBus.on(UI_EVENTS.COINS_UPDATED, this.onCoinsUpdated, this);
    uiEventBus.on(UI_EVENTS.DISTANCE_UPDATED, this.onDistanceUpdated, this);
  }

  private onScoreUpdated(score: number): void {
    this.score = score;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private onCoinsUpdated(coins: number): void {
    this.coins = coins;
    this.coinsText.setText(`Coins: ${this.coins}`);
  }

  private onDistanceUpdated(distance: number): void {
    this.distance = distance;
    this.distanceText.setText(`Distance: ${this.distance}m`);
  }

  destroy(): void {
    uiEventBus.off(UI_EVENTS.SCORE_UPDATED, this.onScoreUpdated, this);
    uiEventBus.off(UI_EVENTS.COINS_UPDATED, this.onCoinsUpdated, this);
    uiEventBus.off(UI_EVENTS.DISTANCE_UPDATED, this.onDistanceUpdated, this);
    this.scoreText.destroy();
    this.coinsText.destroy();
    this.distanceText.destroy();
  }
}