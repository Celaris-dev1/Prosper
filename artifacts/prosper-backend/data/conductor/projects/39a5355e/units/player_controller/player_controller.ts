import Phaser from 'phaser';

/**
 * PlayerController - handles all movement, physics, and animation state for a
 * platformer player in Phaser 3.
 *
 * Features:
 * - Run with acceleration/deceleration
 * - Jump with variable height (hold to jump higher)
 * - Double jump
 * - Wall slide and wall jump
 * - Coyote time (short grace period after leaving a ledge)
 * - Animation state machine (idle, run, jump, fall, wall-slide, double-jump)
 *
 * Usage:
 *   const player = new PlayerController(scene, x, y, 'playerTexture');
 *   scene.add.existing(player);
 *   scene.physics.add.existing(player);
 *   player.setCollideWorldBounds(true);
 */
export default class PlayerController extends Phaser.Physics.Arcade.Sprite {
  // Movement constants
  private readonly MAX_SPEED = 300;
  private readonly ACCELERATION = 1200;
  private readonly DECELERATION = 800;
  private readonly JUMP_VELOCITY = -600;
  private readonly DOUBLE_JUMP_VELOCITY = -500;
  private readonly WALL_SLIDE_SPEED = 100;
  private readonly WALL_JUMP_VELOCITY_X = 250;
  private readonly WALL_JUMP_VELOCITY_Y = -450;
  private readonly COYOTE_TIME_MS = 80;

  // Input state
  private cursors!: {
    left: Phaser.Input.Keyboard.Key;
    right: Phaser.Input.Keyboard.Key;
    up: Phaser.Input.Keyboard.Key;
    space: Phaser.Input.Keyboard.Key;
  };

  // Movement state
  private isOnGround = false;
  private isOnWall = false;
  private canDoubleJump = true;
  private coyoteTimer = 0;
  private wallSlideSide: 'left' | 'right' | null = null;
  private lastJumpTime = 0;
  private jumpHeld = false;

  // Animation state machine
  private currentAnim = 'idle';

  /**
   * @param scene The Phaser scene this sprite belongs to
   * @param x Initial x position
   * @param y Initial y position
   * @param texture Texture key for the sprite
   */
  constructor(scene: Phaser.Scene, x: number, y: number, texture: string) {
    super(scene, x, y, texture);
    this.scene.add.existing(this);
    this.scene.physics.add.existing(this);

    // Set physics body
    this.setCollideWorldBounds(true);
    this.setDragX(0);
    this.setDamping(true);

    // Initialize input
    this.cursors = this.scene.input.keyboard!.createCursorKeys();
    this.scene.input.keyboard!.addKey('SPACE');
  }

  /**
   * Called by Phaser's scene update loop.
   * @param time Current time
   * @param delta Delta time in ms
   */
  update(time: number, delta: number): void {
    this.handleMovement(delta);
    this.handleJump(time);
    this.handleWallInteraction();
    this.updateAnimation();
  }

  /**
   * Handles horizontal movement (run, stop, wall slide).
   */
  private handleMovement(delta: number): void {
    const leftDown = this.cursors.left.isDown;
    const rightDown = this.cursors.right.isDown;

    // Wall slide detection (only when moving into a wall and not on ground)
    if (!this.isOnGround && this.body.velocity.y > 0) {
      if (this.body.blocked.left || this.body.touching.left) {
        this.isOnWall = true;
        this.wallSlideSide = 'left';
      } else if (this.body.blocked.right || this.body.touching.right) {
        this.isOnWall = true;
        this.wallSlideSide = 'right';
      } else {
        this.isOnWall = false;
        this.wallSlideSide = null;
      }
    } else {
      this.isOnWall = false;
      this.wallSlideSide = null;
    }

    // Apply wall slide velocity
    if (this.isOnWall && !this.isOnGround) {
      if (this.body.velocity.y > this.WALL_SLIDE_SPEED) {
        this.body.velocity.y = this.WALL_SLIDE_SPEED;
      }
      // Reduced horizontal control while wall sliding
      if (this.wallSlideSide === 'left' && leftDown) {
        this.body.velocity.x = -this.MAX_SPEED * 0.5;
      } else if (this.wallSlideSide === 'right' && rightDown) {
        this.body.velocity.x = this.MAX_SPEED * 0.5;
      }
      return;
    }

    // Normal horizontal movement
    if (leftDown && !rightDown) {
      this.body.velocity.x = Math.max(
        this.body.velocity.x - this.ACCELERATION * delta / 1000,
        -this.MAX_SPEED
      );
    } else if (rightDown && !leftDown) {
      this.body.velocity.x = Math.min(
        this.body.velocity.x + this.ACCELERATION * delta / 1000,
        this.MAX_SPEED
      );
    } else {
      // Decelerate
      const deceleration = this.DECELERATION * delta / 1000;
      if (Math.abs(this.body.velocity.x) <= deceleration) {
        this.body.velocity.x = 0;
      } else {
        this.body.velocity.x -= Math.sign(this.body.velocity.x) * deceleration;
      }
    }
  }

  /**
   * Handles jumping, double jump, and coyote time.
   */
  private handleJump(time: number): void {
    // Update coyote timer
    if (this.isOnGround) {
      this.coyoteTimer = this.COYOTE_TIME_MS;
      this.canDoubleJump = true;
    } else {
      this.coyoteTimer = Math.max(0, this.coyoteTimer - (time - this.lastJumpTime));
    }

    const jumpPressed = Phaser.Input.Keyboard.JustDown(this.cursors.space) ||
                        Phaser.Input.Keyboard.JustDown(this.cursors.up);
    const jumpReleased = Phaser.Input.Keyboard.JustUp(this.cursors.space) ||
                         Phaser.Input.Keyboard.JustUp(this.cursors.up);

    if (jumpPressed) {
      // Regular jump (ground or coyote)
      if (this.isOnGround || this.coyoteTimer > 0) {
        this.body.velocity.y = this.JUMP_VELOCITY;
        this.coyoteTimer = 0;
        this.canDoubleJump = true;
        this.lastJumpTime = time;
      }
      // Wall jump
      else if (this.isOnWall) {
        const direction = this.wallSlideSide === 'left' ? 1 : -1;
        this.body.velocity.x = direction * this.WALL_JUMP_VELOCITY_X;
        this.body.velocity.y = this.WALL_JUMP_VELOCITY_Y;
        this.canDoubleJump = true;
        this.lastJumpTime = time;
      }
      // Double jump
      else if (this.canDoubleJump) {
        this.body.velocity.y = this.DOUBLE_JUMP_VELOCITY;
        this.canDoubleJump = false;
        this.lastJumpTime = time;
      }
    }

    // Variable jump height: if jump released early, cut upward velocity
    if (jumpReleased && this.body.velocity.y < -200) {
      this.body.velocity.y = -200;
    }
  }

  /**
   * Handles wall sticking and sliding.
   */
  private handleWallInteraction(): void {
    // If on ground, no wall sliding
    if (this.isOnGround) {
      this.isOnWall = false;
      this.wallSlideSide = null;
    }
  }

  /**
   * Updates the sprite's animation based on current state.
   */
  private updateAnimation(): void {
    let animKey: string;

    if (this.isOnGround) {
      if (Math.abs(this.body.velocity.x) > 10) {
        animKey = 'run';
      } else {
        animKey = 'idle';
      }
    } else if (this.isOnWall) {
      animKey = 'wall-slide';
    } else if (this.body.velocity.y < 0) {
      animKey = this.canDoubleJump ? 'jump' : 'double-jump';
    } else {
      animKey = 'fall';
    }

    if (animKey !== this.currentAnim) {
      this.currentAnim = animKey;
      this.anims.play(animKey, true);
    }
  }

  /**
   * Override to update ground/wall state each frame.
   */
  preUpdate(time: number, delta: number): void {
    super.preUpdate(time, delta);
    this.isOnGround = this.body.blocked.down || this.body.touching.down;
    // Update wall state in preUpdate to ensure body.touching is accurate
    if (!this.isOnGround) {
      if (this.body.blocked.left || this.body.touching.left) {
        this.isOnWall = true;
        this.wallSlideSide = 'left';
      } else if (this.body.blocked.right || this.body.touching.right) {
        this.isOnWall = true;
        this.wallSlideSide = 'right';
      } else {
        this.isOnWall = false;
        this.wallSlideSide = null;
      }
    } else {
      this.isOnWall = false;
      this.wallSlideSide = null;
    }
  }

  /**
   * Returns the current animation state (useful for debugging).
   */
  getCurrentState(): string {
    return this.currentAnim;
  }
}

// ===== USAGE EXAMPLE =====
// In a Phaser scene:
// import PlayerController from './player_controller';
//
// create() {
//   this.player = new PlayerController(this, 100, 400, 'player');
//   this.physics.add.collider(this.player, this.platforms);
// }
//
// update(time, delta) {
//   this.player.update(time, delta);
// }