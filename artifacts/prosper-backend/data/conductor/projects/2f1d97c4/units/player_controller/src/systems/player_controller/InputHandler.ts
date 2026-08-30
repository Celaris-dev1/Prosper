import { INPUT, DIRECTION } from './constants';

export class InputHandler {
  private scene: Phaser.Scene;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey: Phaser.Input.Keyboard.Key;
  private leftKey: Phaser.Input.Keyboard.Key;
  private rightKey: Phaser.Input.Keyboard.Key;
  private upKey: Phaser.Input.Keyboard.Key;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.cursors = this.scene.input.keyboard.createCursorKeys();
    this.spaceKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
    this.leftKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.LEFT);
    this.rightKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.RIGHT);
    this.upKey = this.scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.UP);
  }

  getDirection(): number {
    if (this.cursors.left.isDown || this.leftKey.isDown) {
      return DIRECTION.LEFT;
    } else if (this.cursors.right.isDown || this.rightKey.isDown) {
      return DIRECTION.RIGHT;
    }
    return 0;
  }

  isJumpKeyDown(): boolean {
    return this.cursors.up.isDown || this.spaceKey.isDown || this.upKey.isDown;
  }

  isJumpKeyJustDown(): boolean {
    return (
      Phaser.Input.Keyboard.JustDown(this.cursors.up) ||
      Phaser.Input.Keyboard.JustDown(this.spaceKey) ||
      Phaser.Input.Keyboard.JustDown(this.upKey)
    );
  }

  destroy(): void {
    this.cursors = null as any;
    this.spaceKey.destroy();
    this.leftKey.destroy();
    this.rightKey.destroy();
    this.upKey.destroy();
  }
}