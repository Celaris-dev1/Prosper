import { Phaser } from 'phaser';

export class EnemyAI {
  private enemy: Phaser.Physics.Arcade.Sprite;

  constructor(enemy: Phaser.Physics.Arcade.Sprite) {
    this.enemy = enemy;
  }

  update(): void {
    this.enemy.setVelocityX(Math.random() * 200);
    this.enemy.setVelocityY(Math.random() * 200);
  }
}