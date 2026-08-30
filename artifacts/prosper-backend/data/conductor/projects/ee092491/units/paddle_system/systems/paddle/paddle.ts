import Phaser from 'phaser';
import { PaddleInput, PaddleSide } from './input';
import { PADDLE_SPEED, PADDLE_WIDTH, PADDLE_HEIGHT, PADDLE_MARGIN, PLAYFIELD_WIDTH, PLAYFIELD_HEIGHT } from './constants';

export class Paddle {
  public sprite: Phaser.GameObjects.Rectangle;
  private input: PaddleInput;
  private speed: number;
  private minY: number;
  private maxY: number;

  constructor(scene: Phaser.Scene, x: number, y: number, side: PaddleSide, speed: number = PADDLE_SPEED) {
    this.sprite = scene.add.rectangle(x, y, PADDLE_WIDTH, PADDLE_HEIGHT, 0xffffff);
    this.sprite.setOrigin(0.5, 0.5);
    this.input = new PaddleInput(scene.input.keyboard, side);
    this.speed = speed;
    // Boundary clamping: paddle must stay within playfield vertically
    this.minY = PADDLE_HEIGHT / 2 + PADDLE_MARGIN;
    this.maxY = PLAYFIELD_HEIGHT - PADDLE_HEIGHT / 2 - PADDLE_MARGIN;
  }

  update(delta: number) {
    const direction = this.input.getDirection();
    if (direction !== 0) {
      const move = direction * this.speed * (delta / 1000);
      this.sprite.y += move;
      // Clamp
      this.sprite.y = Phaser.Math.Clamp(this.sprite.y, this.minY, this.maxY);
    }
  }

  destroy() {
    this.input.destroy();
    this.sprite.destroy();
  }
}