import * as Phaser from 'phaser';
import { PLAYER } from './constants';

export class PlayerAnimations {
  private scene: Phaser.Scene;
  private player: Phaser.Physics.Arcade.Sprite;

  constructor(scene: Phaser.Scene, player: Phaser.Physics.Arcade.Sprite) {
    this.scene = scene;
    this.player = player;
  }

  public preload(): void {
    this.scene.load.spritesheet(
      PLAYER.SPRITESHEET_KEY,
      PLAYER.SPRITESHEET_PATH,
      { frameWidth: PLAYER.FRAME_WIDTH, frameHeight: PLAYER.FRAME_HEIGHT }
    );
  }

  public create(): void {
    this.createAnimations();
    this.player.setScale(PLAYER.SCALE);
  }

  public update(): void {
    this.updateAnimationState();
  }

  private createAnimations(): void {
    this.scene.anims.create({
      key: PLAYER.ANIMATIONS.IDLE,
      frames: this.scene.anims.generateFrameNumbers(PLAYER.SPRITESHEET_KEY, { start: 0, end: 3 }),
      frameRate: 8,
      repeat: -1
    });

    this.scene.anims.create({
      key: PLAYER.ANIMATIONS.RUN,
      frames: this.scene.anims.generateFrameNumbers(PLAYER.SPRITESHEET_KEY, { start: 4, end: 7 }),
      frameRate: 12,
      repeat: -1
    });

    this.scene.anims.create({
      key: PLAYER.ANIMATIONS.JUMP,
      frames: [{ key: PLAYER.SPRITESHEET_KEY, frame: 8 }],
      frameRate: 1
    });

    this.scene.anims.create({
      key: PLAYER.ANIMATIONS.FALL,
      frames: [{ key: PLAYER.SPRITESHEET_KEY, frame: 9 }],
      frameRate: 1
    });

    this.scene.anims.create({
      key: PLAYER.ANIMATIONS.DOUBLE_JUMP,
      frames: [{ key: PLAYER.SPRITESHEET_KEY, frame: 10 }],
      frameRate: 1
    });
  }

  private updateAnimationState(): void {
    if (!this.player.body) return;

    const body = this.player.body as Phaser.Physics.Arcade.Body;
    const isGrounded = body.onFloor();
    const velocityY = body.velocity.y;
    const velocityX = body.velocity.x;

    if (!isGrounded) {
      if (velocityY < 0) {
        if (this.player.anims.currentAnim?.key !== PLAYER.ANIMATIONS.DOUBLE_JUMP) {
          this.player.play(PLAYER.ANIMATIONS.JUMP, true);
        }
      } else if (velocityY > 0) {
        this.player.play(PLAYER.ANIMATIONS.FALL, true);
      }
    } else {
      if (Math.abs(velocityX) > 10) {
        this.player.play(PLAYER.ANIMATIONS.RUN, true);
      } else {
        this.player.play(PLAYER.ANIMATIONS.IDLE, true);
      }
    }

    // Flip sprite based on direction
    if (velocityX < 0) {
      this.player.setFlipX(true);
    } else if (velocityX > 0) {
      this.player.setFlipX(false);
    }
  }

  public playDoubleJumpAnimation(): void {
    this.player.play(PLAYER.ANIMATIONS.DOUBLE_JUMP, true);
  }
}