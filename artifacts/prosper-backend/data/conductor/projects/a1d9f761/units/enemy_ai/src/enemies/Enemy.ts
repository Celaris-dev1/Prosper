import Phaser from '../../phaser-shim';

export class Enemy extends Phaser.GameObjects.Sprite {
  speed: number;
  constructor(scene: Phaser.Scene, x: number, y: number, texture: string) {
    super(scene, x, y, texture);
    this.speed = 50;
  }

  update() {
    // Simple AI: move in a sine wave pattern
    const t = this.scene.time.now / 1000;
    this.x += Math.sin(t) * this.speed * 0.01;
    this.y += Math.cos(t) * this.speed * 0.01;
  }
}