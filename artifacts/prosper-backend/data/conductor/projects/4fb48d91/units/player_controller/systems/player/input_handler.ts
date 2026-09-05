import Phaser from 'phaser';

export class InputHandler {
  private scene: Phaser.Scene;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private keys: { [key: string]: Phaser.Input.Keyboard.Key };
  private jumpKey: Phaser.Input.Keyboard.Key;
  private jumpBufferTime: number;
  private lastJumpPressTime: number = 0;
  private isTouch: boolean = false;
  private touchStartX: number = 0;
  private touchStartY: number = 0;
  private touchActive: boolean = false;

  constructor(scene: Phaser.Scene, jumpBufferTime: number = 150) {
    this.scene = scene;
    this.jumpBufferTime = jumpBufferTime;
    if (scene.input.keyboard) {
      this.cursors = scene.input.keyboard.createCursorKeys();
      this.keys = scene.input.keyboard.addKeys('W,A,S,D,SPACE') as any;
      this.jumpKey = this.keys['SPACE'] || this.cursors.up;
      // Track jump key press for buffering
      this.jumpKey.on('down', () => {
        this.lastJumpPressTime = this.scene.time.now;
      });
    }
    // Touch input
    scene.input.on('pointerdown', this.onPointerDown, this);
    scene.input.on('pointerup', this.onPointerUp, this);
  }

  private onPointerDown = (pointer: Phaser.Input.Pointer) => {
    this.isTouch = true;
    this.touchStartX = pointer.x;
    this.touchStartY = pointer.y;
    this.touchActive = true;
    this.lastJumpPressTime = this.scene.time.now;
  };

  private onPointerUp = (pointer: Phaser.Input.Pointer) => {
    this.touchActive = false;
  };

  isLeft(): boolean {
    if (this.isTouch && this.touchActive) {
      return this.touchStartX < this.scene.scale.width / 2;
    }
    return this.cursors.left.isDown || this.keys['A'].isDown;
  }

  isRight(): boolean {
    if (this.isTouch && this.touchActive) {
      return this.touchStartX > this.scene.scale.width / 2;
    }
    return this.cursors.right.isDown || this.keys['D'].isDown;
  }

  isJumpPressed(): boolean {
    return this.jumpKey.isDown || (this.isTouch && this.touchActive);
  }

  isJumpJustPressed(): boolean {
    return Phaser.Input.Keyboard.JustDown(this.jumpKey) || (this.isTouch && this.touchActive && this.scene.time.now - this.lastJumpPressTime < 50);
  }

  consumeJumpBuffer(): boolean {
    if (this.scene.time.now - this.lastJumpPressTime <= this.jumpBufferTime) {
      this.lastJumpPressTime = 0;
      return true;
    }
    return false;
  }

  destroy() {
    this.scene.input.off('pointerdown', this.onPointerDown, this);
    this.scene.input.off('pointerup', this.onPointerUp, this);
  }
}