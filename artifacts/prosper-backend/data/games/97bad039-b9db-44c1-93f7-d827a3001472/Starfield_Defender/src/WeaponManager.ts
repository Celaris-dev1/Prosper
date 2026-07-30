import { Phaser } from 'phaser';

export class WeaponManager {
  private player: Phaser.Physics.Arcade.Sprite;

  constructor(player: Phaser.Physics.Arcade.Sprite) {
    this.player = player;
  }

  hit(enemy: Phaser.Physics.Arcade.Sprite): void {
    enemy.destroy();
  }
}