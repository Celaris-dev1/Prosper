import Phaser from 'phaser';

export type PaddleSide = 'left' | 'right';

export class PaddleInput {
  private upKey: Phaser.Input.Keyboard.Key;
  private downKey: Phaser.Input.Keyboard.Key;
  private side: PaddleSide;
  private keyboard: Phaser.Input.Keyboard.KeyboardPlugin;
  private blurHandler: () => void;

  constructor(keyboard: Phaser.Input.Keyboard.KeyboardPlugin, side: PaddleSide) {
    this.keyboard = keyboard;
    this.side = side;
    if (side === 'left') {
      this.upKey = keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
      this.downKey = keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    } else {
      this.upKey = keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.UP);
      this.downKey = keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.DOWN);
    }
    // Handle window blur to release keys
    this.blurHandler = () => {
      this.upKey.reset();
      this.downKey.reset();
    };
    window.addEventListener('blur', this.blurHandler);
  }

  getDirection(): number {
    const up = this.upKey.isDown;
    const down = this.downKey.isDown;
    if (up && down) return 0; // simultaneous presses cancel
    if (up) return -1;
    if (down) return 1;
    return 0;
  }

  destroy() {
    window.removeEventListener('blur', this.blurHandler);
    this.keyboard.removeKey(this.upKey);
    this.keyboard.removeKey(this.downKey);
  }
}