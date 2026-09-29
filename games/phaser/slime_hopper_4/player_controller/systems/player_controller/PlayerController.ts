import Phaser from 'phaser';
import { PLAYER, PLAYER_EVENTS, DEPTH } from './constants';
import { Actions, KEYMAP, PADMAP, emptyActions } from './input_schema';
import { createPlayerAnimations, updatePlayerAnimation } from './animations';

export interface PlayerControllerOptions {
  x: number;
  y: number;
  /** When true, all input is ignored (cutscenes, pause, game-over). */
  isCutscene?: () => boolean;
}

/**
 * PlayerController — owns the slime avatar sprite, its Arcade body, and all
 * input handling (keyboard, gamepad, touch). Implements variable-height
 * jumps, coyote time, jump buffering, stomp bounce, hurt/knockback with
 * invulnerability, and emits gameplay events for other systems.
 */
export class PlayerController {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  readonly events = new Phaser.Events.EventEmitter();

  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private keys: Record<string, Phaser.Input.Keyboard.Key>;
  private touch = { left: false, right: false, jump: false, jumpEdge: false };
  private lastGroundedAt = 0;
  private jumpQueuedAt = -Infinity;
  private jumping = false;
  private wasOnGround = true;
  private invulnerableUntil = 0;
  private hurtUntil = 0;
  private dead = false;
  private isCutscene: () => boolean;
  private cleanupFns: Array<() => void> = [];

  constructor(private scene: Phaser.Scene, opts: PlayerControllerOptions) {
    this.isCutscene = opts.isCutscene ?? (() => false);

    createPlayerAnimations(scene);

    this.sprite = scene.physics.add.sprite(opts.x, opts.y, 'player_idle');
    this.sprite.setScale(PLAYER.SCALE).setDepth(DEPTH.PLAYER);
    const body = this.body;
    body.setSize(PLAYER.BODY_WIDTH, PLAYER.BODY_HEIGHT)
      .setOffset(PLAYER.BODY_OFFSET_X, PLAYER.BODY_OFFSET_Y);
    body.setMaxVelocity(PLAYER.RUN_SPEED, PLAYER.MAX_FALL_SPEED);
    body.setDragX(PLAYER.DRAG);

    const kb = scene.input.keyboard;
    if (kb) {
      this.cursors = kb.createCursorKeys();
      this.keys = kb.addKeys('A,D,W,SPACE') as Record<string, Phaser.Input.Keyboard.Key>;
    } else {
      this.cursors = {} as Phaser.Types.Input.Keyboard.CursorKeys;
      this.keys = {};
    }
    this.bindTouch();
  }

  get body(): Phaser.Physics.Arcade.Body {
    return this.sprite.body as Phaser.Physics.Arcade.Body;
  }

  get invulnerable(): boolean {
    return this.scene.time.now < this.invulnerableUntil;
  }

  get isDead(): boolean {
    return this.dead;
  }

  get onGround(): boolean {
    return this.body.blocked.down || this.body.touching.down;
  }

  // Touch: hold left/right thirds of the screen to run, middle third to jump.
  private bindTouch(): void {
    const input = this.scene.input;
    input.addPointer(1);
    const width = this.scene.scale.width / 3;
    const update = () => {
      this.touch.left = this.touch.right = false;
      let jump = false;
      for (const p of input.manager.pointers) {
        if (!p.isDown) continue;
        const third = p.x / width;
        if (third < 1) this.touch.left = true;
        else if (third >= 2) this.touch.right = true;
        else jump = true;
      }
      if (jump && !this.touch.jump) this.touch.jumpEdge = true;
      this.touch.jump = jump;
    };
    const events: Array<[string, () => void]> = [
      ['pointerdown', update],
      ['pointerup', update],
      ['pointermove', update],
    ];
    for (const [name, fn] of events) {
      input.on(name, fn);
      this.cleanupFns.push(() => input.off(name, fn));
    }
  }

  // Merge keyboard, gamepad, and touch into canonical Actions.
  // Input is suppressed entirely during cutscenes (spurious keys ignored).
  private readActions(): Actions {
    const a = emptyActions();
    if (this.isCutscene() || this.dead) {
      this.touch.jumpEdge = false;
      return a;
    }
    const c = this.cursors;
    const k = this.keys;
    const pad = this.scene.input.gamepad?.getPad(0);

    a.left = !!(c.left?.isDown || k.A?.isDown || this.touch.left);
    a.right = !!(c.right?.isDown || k.D?.isDown || this.touch.right);
    a.jumpDown = !!(c.up?.isDown || k.W?.isDown || k.SPACE?.isDown || this.touch.jump);

    if (pad) {
      const axis = pad.axes.length > 0 ? pad.axes[0].getValue() : 0;
      if (axis < -0.4) a.left = true;
      if (axis > 0.4) a.right = true;
      for (const b of PADMAP.left) if (pad.buttons[b]?.pressed) a.left = true;
      for (const b of PADMAP.right) if (pad.buttons[b]?.pressed) a.right = true;
      for (const b of PADMAP.jump) {
        if (pad.buttons[b]?.pressed) a.jumpDown = true;
      }
    }

    a.jumpPressed =
      !!Phaser.Input.Keyboard.JustDown(c.up as Phaser.Input.Keyboard.Key) ||
      !!Phaser.Input.Keyboard.JustDown(k.W) ||
      !!Phaser.Input.Keyboard.JustDown(k.SPACE) ||
      this.touch.jumpEdge ||
      (pad ? PADMAP.jump.some((b, i) => pad.buttons[b]?.pressed && !this.prevPadJump[i]) : false);
    this.touch.jumpEdge = false;
    this.prevPadJump = PADMAP.jump.map((b) => !!pad?.buttons[b]?.pressed);

    return a;
  }

  private prevPadJump: boolean[] = PADMAP.jump.map(() => false);

  update(time: number): void {
    if (this.dead) return;
    const body = this.body;
    const ctl = this.readActions();
    const onGround = this.onGround;

    if (onGround) {
      this.lastGroundedAt = time;
      this.jumping = false;
      if (!this.wasOnGround) {
        this.events.emit(PLAYER_EVENTS.LAND, this.sprite.x, this.sprite.y);
      }
    }
    this.wasOnGround = onGround;

    const stunned = time < this.hurtUntil;
    if (!stunned) {
      if (ctl.left === ctl.right) body.setAccelerationX(0);
      else body.setAccelerationX(ctl.left ? -PLAYER.ACCEL : PLAYER.ACCEL);
      if (ctl.left !== ctl.right) this.sprite.setFlipX(ctl.left);
    } else {
      body.setAccelerationX(0);
    }

    // Jump buffering: remember the press, consume it within the window.
    if (ctl.jumpPressed) this.jumpQueuedAt = time;
    const canJump = time - this.lastGroundedAt <= PLAYER.COYOTE_MS && !this.jumping;
    if (!stunned && canJump && time - this.jumpQueuedAt <= PLAYER.JUMP_BUFFER_MS) {
      body.setVelocityY(PLAYER.JUMP_VELOCITY);
      this.jumping = true;
      this.jumpQueuedAt = -Infinity;
      this.events.emit(PLAYER_EVENTS.JUMP, this.sprite.x, this.sprite.y);
    }
    // Variable-height jump: releasing early cuts the rise.
    if (this.jumping && !ctl.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * PLAYER.JUMP_CUT);
      this.jumping = false;
    }

    updatePlayerAnimation(this.sprite, {
      onGround,
      stunned,
      speedX: body.velocity.x,
      walkThreshold: PLAYER.WALK_ANIM_THRESHOLD,
    });
    this.sprite.setAlpha(this.invulnerable ? (Math.floor(time / 80) % 2 ? 0.35 : 1) : 1);
  }

  /** Upward bounce after stomping a beetle. */
  bounce(): void {
    this.body.setVelocityY(PLAYER.STOMP_BOUNCE);
    this.jumping = true;
    this.events.emit(PLAYER_EVENTS.STOMP, this.sprite.x, this.sprite.y);
  }

  /** Called when the player overlaps a collectible. */
  collect(collectible: Phaser.GameObjects.GameObject): void {
    this.events.emit(PLAYER_EVENTS.COLLECT, collectible);
  }

  /** Knockback + invulnerability. Returns false if the hit was ignored. */
  hurt(fromX: number): boolean {
    if (this.invulnerable || this.dead) return false;
    const now = this.scene.time.now;
    this.invulnerableUntil = now + PLAYER.INVULNERABLE_MS;
    this.hurtUntil = now + PLAYER.HURT_STUN_MS;
    const dir = this.sprite.x < fromX ? -1 : 1;
    this.body.setVelocity(dir * PLAYER.HURT_KNOCKBACK_X, PLAYER.HURT_KNOCKBACK_Y);
    this.events.emit(PLAYER_EVENTS.HURT, this.sprite.x, this.sprite.y);
    return true;
  }

  /** Kill the player: freeze input, play hit frame, emit die event. */
  kill(): void {
    if (this.dead) return;
    this.dead = true;
    this.body.setAcceleration(0, 0);
    this.body.setVelocity(0, 0);
    this.sprite.anims.stop();
    this.sprite.setTexture('player_hit');
    this.events.emit(PLAYER_EVENTS.DIE, this.sprite.x, this.sprite.y);
  }

  /** Teleport to a checkpoint/spawn (body.reset moves sprite AND body). */
  respawn(x: number, y: number): void {
    this.dead = false;
    this.jumping = false;
    this.jumpQueuedAt = -Infinity;
    this.body.reset(x, y);
    this.body.setAcceleration(0, 0);
    this.invulnerableUntil = this.scene.time.now + PLAYER.INVULNERABLE_MS;
  }

  destroy(): void {
    this.events.removeAllListeners();
    for (const fn of this.cleanupFns) fn();
    this.cleanupFns = [];
    this.sprite.destroy();
  }
}