import Phaser from 'phaser';
import { ScoreStore } from './score_store';

export class CoinCollector {
  private scene: Phaser.Scene;
  private scoreStore: ScoreStore;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.scoreStore = ScoreStore.getInstance();
  }

  setupCollection(
    player: Phaser.Physics.Arcade.Sprite,
    coins: Phaser.Physics.Arcade.Group
  ): void {
    this.scene.physics.add.overlap(
      player,
      coins,
      this.collectCoin,
      undefined,
      this
    );
  }

  private collectCoin(
    player: Phaser.Physics.Arcade.Sprite,
    coin: Phaser.Physics.Arcade.Image
  ): void {
    if (!coin.active) {
      return; // already collected
    }
    coin.disableBody(true, true); // deactivate and hide
    this.scoreStore.addCoins(1);
    // Optionally play a sound or emit an event
    this.scene.events.emit('coinCollected', coin);
  }
}