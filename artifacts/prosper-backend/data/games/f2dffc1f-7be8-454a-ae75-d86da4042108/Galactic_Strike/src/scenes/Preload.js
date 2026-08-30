import Phaser from 'phaser';
import { COLORS } from '../utils/Constants.js';

export default class Preload extends Phaser.Scene {
  constructor() {
    super('Preload');
  }

  preload() {
    // Generate textures procedurally
    this.createPlayerTexture();
    this.createEnemyTextures();
    this.createBulletTextures();
    this.createExplosionTexture();
    this.createStarfieldTexture();
  }

  createPlayerTexture() {
    const g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.primary, 1);
    g.fillTriangle(0, -20, 15, 15, -15, 15);
    g.fillStyle(COLORS.secondary, 1);
    g.fillTriangle(0, -10, 8, 10, -8, 10);
    g.generateTexture('player', 30, 40);
    g.destroy();
  }

  createEnemyTextures() {
    // Linear enemy (simple square)
    let g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.danger, 1);
    g.fillRect(-15, -15, 30, 30);
    g.fillStyle(COLORS.text, 0.5);
    g.fillRect(-10, -10, 20, 20);
    g.generateTexture('enemy_linear', 30, 30);
    g.destroy();

    // Zigzag enemy (diamond)
    g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.secondary, 1);
    g.fillPoints([
      { x: 0, y: -20 },
      { x: 20, y: 0 },
      { x: 0, y: 20 },
      { x: -20, y: 0 }
    ], true);
    g.fillStyle(COLORS.text, 0.5);
    g.fillPoints([
      { x: 0, y: -10 },
      { x: 10, y: 0 },
      { x: 0, y: 10 },
      { x: -10, y: 0 }
    ], true);
    g.generateTexture('enemy_zigzag', 40, 40);
    g.destroy();

    // Boss texture (large)
    g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.danger, 1);
    g.fillRoundedRect(-40, -30, 80, 60, 10);
    g.fillStyle(COLORS.primary, 1);
    g.fillCircle(0, 0, 20);
    g.fillStyle(COLORS.text, 1);
    g.fillCircle(0, 0, 10);
    g.generateTexture('boss', 80, 60);
    g.destroy();
  }

  createBulletTextures() {
    // Player bullet
    let g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.primary, 1);
    g.fillRect(-3, -10, 6, 20);
    g.generateTexture('bullet', 6, 20);
    g.destroy();

    // Enemy bullet
    g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.danger, 1);
    g.fillCircle(0, 0, 5);
    g.generateTexture('enemyBullet', 10, 10);
    g.destroy();
  }

  createExplosionTexture() {
    const g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.secondary, 1);
    g.fillCircle(0, 0, 20);
    g.fillStyle(COLORS.primary, 1);
    g.fillCircle(0, 0, 10);
    g.generateTexture('explosion', 40, 40);
    g.destroy();
  }

  createStarfieldTexture() {
    const g = this.make.graphics({ x: 0, y: 0, add: false });
    g.fillStyle(COLORS.text, 0.8);
    for (let i = 0; i < 100; i++) {
      const x = Phaser.Math.Between(0, 800);
      const y = Phaser.Math.Between(0, 600);
      g.fillCircle(x, y, Phaser.Math.Between(1, 3));
    }
    g.generateTexture('starfield', 800, 600);
    g.destroy();
  }

  create() {
    this.scene.start('Menu');
  }
}