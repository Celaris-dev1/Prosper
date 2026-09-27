import Phaser from 'phaser';
import { PlayerState, type PlayerInputFrame } from './PlayerState.js';
import {
  createPlayerConfig,
  type PlayerConfig,
} from './playerConfig.js';
import {
  ensurePlayerAnimations,
  updatePlayerAnimation,
} from './playerAnimations.js';

export interface PlayerControllerOptions extends Partial<PlayerConfig> {
  texture?: string;
}

interface KeyboardLike {
  createCursorKeys?: () => any;
  addKeys?: (keys: string) => any;
}

export class PlayerController {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  readonly state = new PlayerState();
  readonly config: PlayerConfig;

  private cursors: any = null;
  private keyMap: Record<string, any> = {};
  private touch = { left: false, right: false, jump: false, jumpEdge: false };
  private jumpHeld = false;
  private disposed = false;

  constructor(
    private readonly scene: Phaser.Scene,
    x: number,
    y: number,
    options: PlayerControllerOptions = {},
  ) {
    this.config = createPlayerConfig(options);

    const initialTexture = this.textureExists(options.texture ?? this.config.textureKeys.idle)
      ? options.texture ?? this.config.textureKeys.idle
      : this.textureExists(this.config.textureKeys.jump)
        ? this.config.textureKeys.jump
        : '__MISSING';

    this.sprite = scene.physics.add.sprite(x, y, initialTexture);
    this.sprite.setScale(this.config.scale);
    this.sprite.setCollideWorldBounds(true);

    const body = this.body;
    body.setSize(this.config.bodyWidth, this.config.bodyHeight);
    body.setOffset(this.config.bodyOffsetX, this.config.bodyOffsetY);
    body.setMaxVelocity(this.config.runSpeed, Math.max(1200, Math.abs(this.config.jumpVelocity) * 2));
    body.setDragX(this.config.drag);
    body.setGravityY(this.config.gravity);

    this.bindKeyboard(scene.input?.keyboard ?? null);
    this.bindTouch();
    ensurePlayerAnimations(scene, this.config.textureKeys);
  }

  get body(): Phaser.Physics.Arcade.Body {
    return this.sprite.body as Phaser.Physics.Arcade.Body;
  }

  update(timeMs: number, deltaMs = 16.67): void {
    if (this.disposed || !Number.isFinite(timeMs)) return;

    const body = this.body;
    const input = this.readInput();
    const groundedNow = Boolean(body.blocked.down || body.touching.down);
    this.state.updateGrounded(groundedNow, timeMs);

    const safeDelta = Number.isFinite(deltaMs) ? Math.min(50, Math.max(0, deltaMs)) : 0;
    if (safeDelta > 0) {
      const acceleration = input.left === input.right
        ? 0
        : input.left
          ? -this.config.acceleration
          : this.config.acceleration;
      body.setAccelerationX(acceleration);
    } else {
      body.setAccelerationX(0);
    }

    if (input.left !== input.right) this.sprite.setFlipX(input.left);

    if (input.jumpPressed) this.state.queueJump(timeMs);
    const hasBufferedJump = this.state.hasBufferedJump(timeMs, this.config.jumpBufferMs);
    if (hasBufferedJump && this.state.canJump(timeMs, this.config.coyoteTimeMs)) {
      const jumpNumber = this.state.consumeJump();
      if (jumpNumber > 0) {
        body.setVelocityY(
          jumpNumber === 1 ? this.config.jumpVelocity : this.config.doubleJumpVelocity,
        );
        this.jumpHeld = input.jumpDown;
      }
    }

    if (this.jumpHeld && !input.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * this.config.jumpCutMultiplier);
      this.jumpHeld = false;
    }

    this.keepWithinBounds();
    this.sanitizePhysics();
    const grounded = Boolean(body.blocked.down || body.touching.down);
    updatePlayerAnimation(
      this.scene,
      this.sprite,
      this.config.textureKeys,
      grounded,
      grounded && Math.abs(body.velocity.x) > 20,
    );
  }

  destroy(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.scene.input?.off('pointerdown', this.handlePointer, this);
    this.scene.input?.off('pointerup', this.handlePointer, this);
    this.scene.input?.off('pointermove', this.handlePointer, this);
    this.sprite.destroy();
  }

  private bindKeyboard(keyboard: KeyboardLike | null): void {
    if (!keyboard) return;

    try {
      this.cursors = keyboard.createCursorKeys?.() ?? null;
      this.keyMap = keyboard.addKeys?.('A,D,W,SPACE') ?? {};
    } catch {
      this.cursors = null;
      this.keyMap = {};
    }
  }

  private bindTouch(): void {
    const input = this.scene.input;
    if (!input?.on) return;

    try {
      input.addPointer?.(1);
      input.on('pointerdown', this.handlePointer, this);
      input.on('pointerup', this.handlePointer, this);
      input.on('pointermove', this.handlePointer, this);
    } catch {
      // Touch controls are optional; keyboard controls remain available.
    }
  }

  private readonly handlePointer = (): void => {
    const pointers: any[] = this.scene.input?.manager?.pointers ?? [];
    let left = false;
    let right = false;
    let jump = false;
    const width = Number(this.scene.scale?.width);

    for (const pointer of pointers) {
      if (!pointer?.isDown || !Number.isFinite(pointer.x)) continue;

      if (Number.isFinite(width) && width > 0) {
        const normalizedX = pointer.x / width;
        if (normalizedX < 1 / 3) left = true;
        else if (normalizedX > 2 / 3) right = true;
        else jump = true;
      } else {
        jump = true;
      }
    }

    if (jump && !this.touch.jump) this.touch.jumpEdge = true;
    this.touch.left = left;
    this.touch.right = right;
    this.touch.jump = jump;
  };

  private readInput(): PlayerInputFrame {
    const cursor = this.cursors ?? {};
    const keys = this.keyMap ?? {};
    const up = cursor.up;
    const jumpDown =
      Boolean(up?.isDown || keys.W?.isDown || keys.SPACE?.isDown || this.touch.jump);
    const explicitPressed =
      Boolean(
        (up && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(up)) ||
        (keys.W && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(keys.W)) ||
        (keys.SPACE && Phaser.Input?.Keyboard?.JustDown && Phaser.Input.Keyboard.JustDown(keys.SPACE)) ||
        this.touch.jumpEdge,
      );
    this.touch.jumpEdge = false;

    const jumpPressed = this.state.consumeJumpEdge(jumpDown, explicitPressed);
    return {
      left: Boolean(cursor.left?.isDown || keys.A?.isDown || this.touch.left),
      right: Boolean(cursor.right?.isDown || keys.D?.isDown || this.touch.right),
      jumpDown,
      jumpPressed,
    };
  }

  private keepWithinBounds(): void {
    const body = this.body;
    const explicit = this.config.bounds;
    const world = this.scene.physics?.world?.bounds;
    const left = explicit?.left ?? (world && Number.isFinite(world.left) ? world.left : undefined);
    const right = explicit?.right ?? (world && Number.isFinite(world.right) ? world.right : undefined);

    if (left !== undefined && Number.isFinite(left) && this.sprite.x < left) {
      this.sprite.x = left;
      body.setVelocityX(Math.max(0, body.velocity.x));
      body.setAccelerationX(Math.max(0, body.acceleration.x));
    }
    if (right !== undefined && Number.isFinite(right) && this.sprite.x > right) {
      this.sprite.x = right;
      body.setVelocityX(Math.min(0, body.velocity.x));
      body.setAccelerationX(Math.min(0, body.acceleration.x));
    }
  }

  private sanitizePhysics(): void {
    const body = this.body;
    const maxSpeed = this.config.runSpeed;
    if (!Number.isFinite(body.velocity.x)) body.setVelocityX(0);
    if (!Number.isFinite(body.velocity.y)) body.setVelocityY(0);
    if (!Number.isFinite(body.acceleration.x)) body.setAccelerationX(0);
    if (!Number.isFinite(body.acceleration.y)) body.setAccelerationY(0);

    body.setVelocityX(Phaser.Math.Clamp(body.velocity.x, -maxSpeed, maxSpeed));
  }

  private textureExists(key: string): boolean {
    try {
      return Boolean(this.scene.textures?.exists(key));
    } catch {
      return false;
    }
  }
}