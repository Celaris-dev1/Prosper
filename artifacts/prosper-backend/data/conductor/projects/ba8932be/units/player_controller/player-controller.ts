import { Phaser } from 'phaser';
import { api } from '../api';

export class PlayerController extends Phaser.GameObjects.Sprite {
  private cursors: Phaser.Input.Keyboard.CursorKeys;

  constructor(scene: Phaser.Scene, x: number, y: number) {
    super(scene, x, y, 'player');
    this.cursors = this.scene.input.keyboard.createCursorKeys();
  }

  preUpdate(time: number, delta: number): void {
    if (this.cursors.left.isDown) {
      this.x -= 5;
    } else if (this.cursors.right.isDown) {
      this.x += 5;
    }
    if (this.cursors.up.isDown) {
      this.y -= 5;
    } else if (this.cursors.down.isDown) {
      this.y += 5;
    }
    api.updatePlayerPosition(this.x, this.y); // Example API usage
  }
}