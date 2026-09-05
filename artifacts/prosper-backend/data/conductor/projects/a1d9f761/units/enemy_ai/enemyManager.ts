import Phaser from './phaser-shim';
import { Enemy } from './enemy';

export class EnemyManager {
  enemies: Enemy[];
  constructor(scene: Phaser.Scene) {
    this.enemies = [];
    // spawn some enemies
    for (let i = 0; i < 5; i++) {
      const enemy = new Enemy(scene, i * 100, 100, 'enemy');
      this.enemies.push(enemy);
    }
  }

  update() {
    this.enemies.forEach(enemy => enemy.update());
  }
}