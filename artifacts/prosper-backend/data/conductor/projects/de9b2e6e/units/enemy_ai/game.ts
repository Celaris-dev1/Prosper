import Phaser from 'phaser';
import { EnemyAI } from './enemy_ai/index';

const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT
  }
};

class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    this.load.image('enemy', 'assets/enemy.png'); // Assume enemy image exists
  }

  create() {
    const enemyAI = new EnemyAI(this, 100, 100, [
      new Phaser.Math.Vector2(200, 200),
      new Phaser.Math.Vector2(400, 400)
    ]);
  }

  update(time: number, delta: number) {
    // Game scene update, currently empty
  }
}

const game = new Phaser.Game(config);