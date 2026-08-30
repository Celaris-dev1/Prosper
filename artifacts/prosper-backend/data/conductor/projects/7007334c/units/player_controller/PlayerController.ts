import Phaser from 'phaser';

/**
 * PlayerController - Handles movement, jumping, double-jump, wall-slide,
 * coyote time, and animation state machine for a Phaser platformer.
 *
 * Usage:
 *   const player = new PlayerController(scene, x, y, 'player');
 *   scene.physics.add.existing(player);
 *   player.setCollideWorldBounds(true);
 *   // Add to scene update loop
 *   scene.events.on('update', (time, delta) => player.update(time, delta));
 */
export class PlayerController extends Phaser.Physics.Arcade.Sprite {
  // Physics tuning parameters (public for easy tweaking)
  public speed: number = 200;          // horizontal movement speed (px/s)
  public jumpVelocity: number = -400;  // initial jump velocity (negative = up)
  public doubleJumpVelocity: number = -350;
  public wallSlideSpeed: number = 150; // max vertical speed while wall-sliding
  public coyoteTime: number = 100;     // ms after leaving ground to still jump
  public jumpBufferTime: number = 100; // ms to buffer a jump press
  public wallJumpVelocityX: number = 300;
  public wallJumpVelocityY: number = -350;

  // Internal state
  private coyoteTimer: number = 0;
  private jumpBufferTimer: number = 0;
  private canDoubleJump: boolean = true;
  private isWallSliding: boolean = false;
  private wallDirection: number = 0; // -1 left, 1 right, 0 none
  private jumpPressed: boolean = false;
  private jumpHeld: boolean = false;
  private prevFacing: number = 1; // 1 right, -1 left

  // Animation state machine
  private animState: string = 'idle';
  private static readonly ANIM_KEYS = {
    IDLE: 'idle',
    RUN: 'run',
    JUMP: 'jump',
    FALL: 'fall',
    DOUBLE_JUMP: 'doubleJump',
    WALL_SLIDE: 'wallSlide',
  } as const;

  constructor(scene: Phaser.Scene, x: number, y: number, texture: string) {
    super(scene, x, y, texture);
    scene.add.existing(this);
    scene.physics.add.existing(this);

    // Validate physics parameters
    this.validatePhysicsParams();

    // Set body size and offset (adjust for your sprite)
    const body = this.body as Phaser.Physics.Arcade.Body;
    body.setSize(this.width * 0.6, this.height * 0.8);
    body.setOffset(this.width * 0.2, this.height * 0.2);
    body.setCollideWorldBounds(true);
    body.setMaxVelocityX(this.speed);
    body.setMaxVelocityY(600); // terminal fall speed

    // Create animations (placeholders - ensure you have these keys in your texture atlas)
    this.createAnimations();
  }

  /**
   * Called every frame by the scene's update loop.
   */
  public update(time: number, delta: number): void {
    const body = this.body as Phaser.Physics.Arcade.Body;

    // Reset per-frame flags
    this.isWallSliding = false;
    this.wallDirection = 0;

    // 1. Horizontal movement
    const cursors = this.scene.input.keyboard?.createCursorKeys();
    if (cursors) {
      const left = cursors.left.isDown;
      const right = cursors.right.isDown;
      if (left && !right) {
        this.setVelocityX(-this.speed);
        this.setFlipX(true);
        this.prevFacing = -1;
      } else if (right && !left) {
        this.setVelocityX(this.speed);
        this.setFlipX(false);
        this.prevFacing = 1;
      } else {
        this.setVelocityX(0);
      }
    } else {
      // Fallback to no input (debug)
      this.setVelocityX(0);
    }

    // 2. Jump input (with buffer)
    const jumpJustPressed = Phaser.Input.Keyboard.JustDown(cursors?.space ?? this.scene.input.keyboard?.addKey('SPACE'));
    if (jumpJustPressed) {
      this.jumpBufferTimer = this.jumpBufferTime;
    }

    // 3. Coyote time: reset when on ground or when just left ground
    if (body.blocked.down || body.touching.down) {
      this.coyoteTimer = this.coyoteTime;
      this.canDoubleJump = true;
    } else {
      this.coyoteTimer = Math.max(0, this.coyoteTimer - delta);
    }

    // 4. Wall detection (requires a tilemap layer with colliders)
    //    We check if we're against a wall and not on ground.
    const touchingLeft = body.blocked.left || body.touching.left;
    const touchingRight = body.blocked.right || body.touching.right;
    if (!body.blocked.down && (touchingLeft || touchingRight)) {
      this.isWallSliding = true;
      this.wallDirection = touchingLeft ? -1 : 1;
      // Limit fall speed while wall sliding
      if (body.velocity.y > this.wallSlideSpeed) {
        body.setVelocityY(this.wallSlideSpeed);
      }
    }

    // 5. Jump execution with priority: wall jump > normal jump > double jump
    if (this.jumpBufferTimer > 0) {
      // Wall jump takes precedence
      if (this.isWallSliding) {
        this.doWallJump();
        this.jumpBufferTimer = 0;
      } else if (this.coyoteTimer > 0) {
        // Normal jump
        this.setVelocityY(this.jumpVelocity);
        this.jumpBufferTimer = 0;
        this.coyoteTimer = 0;
        this.canDoubleJump = true;
      } else if (this.canDoubleJump) {
        // Double jump
        this.setVelocityY(this.doubleJumpVelocity);
        this.canDoubleJump = false;
        this.jumpBufferTimer = 0;
      }
    }

    // 6. Variable jump height: if jump released early, cut upward velocity
    if (!jumpHeld && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * 0.5);
    }

    // 7. Update animation state machine
    this.updateAnimation();

    // 8. Decrement timers
    this.jumpBufferTimer = Math.max(0, this.jumpBufferTimer - delta);
  }

  /**
   * Called when a jump is initiated. Override for custom effects.
   */
  protected doWallJump(): void {
    const dir = this.wallDirection;
    this.setVelocity(this.wallJumpVelocityX * -dir, this.wallJumpVelocityY);
    // Flip to face away from wall
    this.setFlipX(dir === 1);
    this.prevFacing = dir === 1 ? -1 : 1;
    // Reset double jump availability
    this.canDoubleJump = true;
  }

  /**
   * Validate physics parameters to prevent NaN or invalid values.
   */
  private validatePhysicsParams(): void {
    if (!Number.isFinite(this.speed) || this.speed <= 0) {
      throw new Error('speed must be a positive finite number');
    }
    if (!Number.isFinite(this.jumpVelocity) || this.jumpVelocity >= 0) {
      throw new Error('jumpVelocity must be a negative finite number');
    }
    if (!Number.isFinite(this.doubleJumpVelocity) || this.doubleJumpVelocity >= 0) {
      throw new Error('doubleJumpVelocity must be a negative finite number');
    }
    if (!Number.isFinite(this.wallSlideSpeed) || this.wallSlideSpeed < 0) {
      throw new Error('wallSlideSpeed must be a non-negative finite number');
    }
    if (!Number.isFinite(this.coyoteTime) || this.coyoteTime < 0) {
      throw new Error('coyoteTime must be a non-negative finite number');
    }
    if (!Number.isFinite(this.jumpBufferTime) || this.jumpBufferTime < 0) {
      throw new Error('jumpBufferTime must be a non-negative finite number');
    }
    if (!Number.isFinite(this.wallJumpVelocityX) || this.wallJumpVelocityX <= 0) {
      throw new Error('wallJumpVelocityX must be a positive finite number');
    }
    if (!Number.isFinite(this.wallJumpVelocityY) || this.wallJumpVelocityY >= 0) {
      throw new Error('wallJumpVelocityY must be a negative finite number');
    }
  }

  /**
   * Set up animation clips. You must have these in your atlas.
   */
  private createAnimations(): void {
    const anims = this.scene.anims;
    if (!anims.exists(PlayerController.ANIM_KEYS.IDLE)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.IDLE,
        frames: anims.generateFrameNumbers('player', { start: 0, end: 3 }),
        frameRate: 8,
        repeat: -1,
      });
    }
    if (!anims.exists(PlayerController.ANIM_KEYS.RUN)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.RUN,
        frames: anims.generateFrameNumbers('player', { start: 4, end: 9 }),
        frameRate: 12,
        repeat: -1,
      });
    }
    if (!anims.exists(PlayerController.ANIM_KEYS.JUMP)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.JUMP,
        frames: anims.generateFrameNumbers('player', { start: 10, end: 10 }),
        frameRate: 1,
        repeat: 0,
      });
    }
    if (!anims.exists(PlayerController.ANIM_KEYS.FALL)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.FALL,
        frames: anims.generateFrameNumbers('player', { start: 11, end: 11 }),
        frameRate: 1,
        repeat: 0,
      });
    }
    if (!anims.exists(PlayerController.ANIM_KEYS.DOUBLE_JUMP)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.DOUBLE_JUMP,
        frames: anims.generateFrameNumbers('player', { start: 12, end: 13 }),
        frameRate: 6,
        repeat: 0,
      });
    }
    if (!anims.exists(PlayerController.ANIM_KEYS.WALL_SLIDE)) {
      anims.create({
        key: PlayerController.ANIM_KEYS.WALL_SLIDE,
        frames: anims.generateFrameNumbers('player', { start: 14, end: 15 }),
        frameRate: 4,
        repeat: -1,
      });
    }
  }

  /**
   * Update the animation based on current state.
   */
  private updateAnimation(): void {
    const body = this.body as Phaser.Physics.Arcade.Body;
    let newState: string = PlayerController.ANIM_KEYS.IDLE;

    if (this.isWallSliding) {
      newState = PlayerController.ANIM_KEYS.WALL_SLIDE;
    } else if (body.velocity.y < 0) {
      // Moving upward
      newState = this.canDoubleJump ? PlayerController.ANIM_KEYS.JUMP : PlayerController.ANIM_KEYS.DOUBLE_JUMP;
    } else if (body.velocity.y > 0 && !body.blocked.down) {
      newState = PlayerController.ANIM_KEYS.FALL;
    } else if (Math.abs(body.velocity.x) > 10) {
      newState = PlayerController.ANIM_KEYS.RUN;
    } else {
      newState = PlayerController.ANIM_KEYS.IDLE;
    }

    if (newState !== this.animState) {
      this.animState = newState;
      this.play(newState, true);
    }
  }

  /**
   * Public method to set jump press state (useful for touch controls).
   */
  public setJumpPressed(pressed: boolean): void {
    this.jumpPressed = pressed;
    if (pressed) {
      this.jumpBufferTimer = this.jumpBufferTime;
    }
  }

  /**
   * Public method to set jump hold state for variable jump height.
   */
  public setJumpHeld(held: boolean): void {
    this.jumpHeld = held;
  }
}

// Usage example (inside a Phaser scene):
// const player = new PlayerController(this, 100, 400, 'player');
// this.physics.add.collider(player, platforms);
// this.input.keyboard?.on('keydown-SPACE', () => player.setJumpPressed(true));
// this.input.keyboard?.on('keyup-SPACE', () => player.setJumpHeld(false));
// In scene.update: player.update(time, delta);