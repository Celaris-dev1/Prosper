import * as Phaser from 'phaser';
import { PLAYER, PHYSICS } from './constants';

export class PlayerPhysics {
  private scene: Phaser.Scene;
  private player: Phaser.Physics.Arcade.Sprite;
  private isGrounded: boolean = false;
  private hasDoubleJump: boolean = false;
  private coyoteTimeActive: boolean = false;
  private coyoteTimer: Phaser.Time.TimerEvent | null = null;
  private groundCheckRay: Phaser.GameObjects.Line | null = null;
  private groundCheckGraphics: Phaser.GameObjects.Graphics | null = null;

  constructor(scene: Phaser.Scene, player: Phaser.Physics.Arcade.Sprite) {
    this.scene = scene;
    this.player = player;
    this.setupGroundCheck();
    this.setupPhysicsCallbacks();
  }

  private setupGroundCheck(): void {
    this.groundCheckGraphics = this.scene.add.graphics();
    this.groundCheckRay = this.scene.add.line(
      0, 0,
      0, 0,
      PHYSICS.GROUND_CHECK_RAY_LENGTH,
      PHYSICS.GROUND_CHECK_RAY_LENGTH,
      0xff0000
    ).setVisible(false);
  }

  private setupPhysicsCallbacks(): void {
    this.scene.physics.world.on('worldstep', () => {
      this.updateGroundCheck();
    });
  }

  public preload(): void {
    // Physics preload is handled via scene preload
  }

  public create(): void {
    this.player.setGravityY(PLAYER.GRAVITY);
    this.player.setCollideWorldBounds(true);
    this.player.body?.setSize(20, 30);
    this.player.body?.setOffset(6, 2);
  }

  public update(): void {
    this.updateGroundCheck();
    this.updateCoyoteTime();
  }

  private updateGroundCheck(): void {
    if (!this.player.body) return;

    const body = this.player.body as Phaser.Physics.Arcade.Body;
    const { x, y } = this.player;
    const bottomY = y + body.halfHeight;

    // Cast a ray downward to check for ground
    const ray = new Phaser.Geom.Line(
      x,
      bottomY,
      x,
      bottomY + PHYSICS.GROUND_CHECK_DISTANCE
    );

    const hits = this.scene.physics.world.rayCast(ray, { collisionGroup: this.scene.physics.world.colliders });
    this.isGrounded = hits.length > 0;

    if (this.isGrounded && !this.coyoteTimeActive) {
      this.hasDoubleJump = true;
    }
  }

  private updateCoyoteTime(): void {
    if (this.isGrounded) {
      this.coyoteTimeActive = false;
      if (this.coyoteTimer) {
        this.coyoteTimer.destroy();
        this.coyoteTimer = null;
      }
      return;
    }

    if (!this.coyoteTimeActive && !this.isGrounded) {
      this.coyoteTimeActive = true;
      this.coyoteTimer = this.scene.time.addEvent({
        delay: PLAYER.COYOTE_TIME_MS,
        callback: () => {
          this.coyoteTimeActive = false;
        },
        callbackScope: this
      });
    }
  }

  public canJump(): boolean {
    return this.isGrounded || this.coyoteTimeActive;
  }

  public canDoubleJump(): boolean {
    return this.hasDoubleJump && !this.isGrounded;
  }

  public jump(force: number): void {
    if (!this.player.body) return;
    this.player.setVelocityY(force);
    this.hasDoubleJump = false;
    this.coyoteTimeActive = false;
    if (this.coyoteTimer) {
      this.coyoteTimer.destroy();
      this.coyoteTimer = null;
    }
  }

  public doubleJump(force: number): void {
    this.player.setVelocityY(force);
    this.hasDoubleJump = false;
  }

  public moveLeft(speed: number): void {
    this.player.setVelocityX(-speed);
  }

  public moveRight(speed: number): void {
    this.player.setVelocityX(speed);
  }

  public stopHorizontal(): void {
    this.player.setVelocityX(0);
  }

  public getIsGrounded(): boolean {
    return this.isGrounded;
  }

  public getHasDoubleJump(): boolean {
    return this.hasDoubleJump;
  }

  public resetDoubleJump(): void {
    this.hasDoubleJump = true;
  }
}