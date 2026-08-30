import { Direction, DIRECTIONS } from './config';

export class InputHandler {
  private keys: Phaser.Types.Input.Keyboard.CursorKeys;
  private touchStartX: number = 0;
  private touchStartY: number = 0;
  private minSwipeDistance: number = 30;

  constructor(private scene: Phaser.Scene) {
    this.keys = this.scene.input.keyboard.createCursorKeys();
    this.setupTouchInput();
  }

  private setupTouchInput(): void {
    this.scene.input.on('pointerdown', (pointer: Phaser.Input.Pointer) => {
      this.touchStartX = pointer.x;
      this.touchStartY = pointer.y;
    });

    this.scene.input.on('pointerup', (pointer: Phaser.Input.Pointer) => {
      const dx = pointer.x - this.touchStartX;
      const dy = pointer.y - this.touchStartY;
      const absDx = Math.abs(dx);
      const absDy = Math.abs(dy);

      if (absDx > this.minSwipeDistance || absDy > this.minSwipeDistance) {
        if (absDx > absDy) {
          this.scene.events.emit('direction-change', dx > 0 ? DIRECTIONS.RIGHT : DIRECTIONS.LEFT);
        } else {
          this.scene.events.emit('direction-change', dy > 0 ? DIRECTIONS.DOWN : DIRECTIONS.UP);
        }
      }
    });
  }

  public update(): Direction | null {
    if (this.keys.left.isDown) {
      return DIRECTIONS.LEFT;
    } else if (this.keys.right.isDown) {
      return DIRECTIONS.RIGHT;
    } else if (this.keys.up.isDown) {
      return DIRECTIONS.UP;
    } else if (this.keys.down.isDown) {
      return DIRECTIONS.DOWN;
    }
    return null;
  }
}