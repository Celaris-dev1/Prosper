import { Scene } from 'phaser';
import { config } from '../config';

export class Game extends Scene {
  private player: Phaser.Physics.Arcade.Sprite;
  private enemies: Phaser.Physics.Arcade.Group;
  private powerUps: Phaser.Physics.Arcade.Group;
  private score: number;
  private lives: number;

  constructor() {
    super('Game');
  }

  create() {
    this.score = 0;
    this.lives = 3;

    this.player = this.physics.add.sprite(100, 100, 'ship');
    this.player.setCollideWorldBounds(true);

    this.enemies = this.physics.add.group();
    this.powerUps = this.physics.add.group();

    this.physics.add.collider(this.player, this.enemies, (player, enemy) => {
      this.lives--;
      enemy.destroy();
    });

    this.physics.add.collider(this.player, this.powerUps, (player, powerUp) => {
      this.score++;
      powerUp.destroy();
    });

    this.add.text(10, 10, `Score: ${this.score}`, {
      fontSize: 24,
      fill: '#ffffff'
    });

    this.add.text(10, 40, `Lives: ${this.lives}`, {
      fontSize: 24,
      fill: '#ffffff'
    });

    this.add.text(10, 70, `Wave: 1`, {
      fontSize: 24,
      fill: '#ffffff'
    });

    this.taskWait(1000, () => {
      this.enemies.createMultiple({
        key: 'enemy',
        frameQuantity: 10,
        setXY: { x: Math.random() * 800, y: Math.random() * 600 }
      });
    });
  }

  update(time, delta) {
    this.enemies.children.each((enemy) => {
      enemy.setVelocityX(Math.random() * 200);
      enemy.setVelocityY(Math.random() * 200);
    });

    this.powerUps.children.each((powerUp) => {
      powerUp.setVelocityX(Math.random() * 200);
      powerUp.setVelocityY(Math.random() * 200);
    });
  }

  taskWait(ms: number, callback: () => void) {
    setTimeout(() => {
      callback();
    }, ms);
  }
}