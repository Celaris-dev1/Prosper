import Phaser from 'phaser';
import { PLAYER, DEPTH, GAME_WIDTH } from '../../../core_config/systems/core/config';
import { ANIMS } from '../../../asset_system/systems/assets/asset_keys';
import { playSfx } from '../../../asset_system/systems/assets/audio';

interface Controls {
  left: boolean;
  right: boolean;
  jumpDown: boolean;      // held this frame
  jumpPressed: boolean;   // went down this frame
}

// The player character: input, movement feel (acceleration, coyote time,
// jump buffering, variable jump height), animation and damage state.
export class Player {
  readonly sprite: Phaser.Physics.Arcade.Sprite;
  private cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  private keys: Record<'A' | 'D' | 'W' | 'SPACE', Phaser.Input.Keyboard.Key>;
  private lastGroundedAt = 0;
  private jumpQueuedAt = -Infinity;
  private jumping = false;
  private invulnerableUntil = 0;
  private hurtUntil = 0;
  private touch = { left: false, right: false, jump: false, jumpEdge: false };
  lastSafe: Phaser.Math.Vector2;

  constructor(private scene: Phaser.Scene, x: number, y: number) {
    this.sprite = scene.physics.add.sprite(x, y, 'player_idle');
    this.sprite.setScale(PLAYER.SCALE).setDepth(DEPTH.PLAYER).setCollideWorldBounds(false);
    // The 128px frame has transparent padding; fit the body to the character.
    const body = this.sprite.body as Phaser.Physics.Arcade.Body;
    body.setSize(64, 96).setOffset(32, 30);
    body.setMaxVelocity(PLAYER.RUN_SPEED, 1200);
    body.setDragX(PLAYER.DRAG);
    this.lastSafe = new Phaser.Math.Vector2(x, y);

    const kb = scene.input.keyboard!;
    this.cursors = kb.createCursorKeys();
    this.keys = kb.addKeys('A,D,W,SPACE') as Player['keys'];
    this.bindTouch();
  }

  // Touch: hold the left/right thirds of the screen to run, tap the middle
  // third (or anywhere with a second finger) to jump.
  private bindTouch(): void {
    const input = this.scene.input;
    input.addPointer(1);
    const update = () => {
      this.touch.left = this.touch.right = false;
      let jump = false;
      for (const p of input.manager.pointers) {
        if (!p.isDown) continue;
        const third = p.x / (GAME_WIDTH / 3);
        if (third < 1) this.touch.left = true;
        else if (third >= 2) this.touch.right = true;
        else jump = true;
      }
      if (jump && !this.touch.jump) this.touch.jumpEdge = true;
      this.touch.jump = jump;
    };
    input.on('pointerdown', update);
    input.on('pointerup', update);
    input.on('pointermove', update);
  }

  private readControls(): Controls {
    const k = this.keys;
    const c = this.cursors;
    const jumpPressed = Phaser.Input.Keyboard.JustDown(c.up!) || Phaser.Input.Keyboard.JustDown(k.W)
      || Phaser.Input.Keyboard.JustDown(k.SPACE) || this.touch.jumpEdge;
    this.touch.jumpEdge = false;
    return {
      left: c.left!.isDown || k.A.isDown || this.touch.left,
      right: c.right!.isDown || k.D.isDown || this.touch.right,
      jumpDown: c.up!.isDown || k.W.isDown || k.SPACE.isDown || this.touch.jump,
      jumpPressed,
    };
  }

  get body(): Phaser.Physics.Arcade.Body {
    return this.sprite.body as Phaser.Physics.Arcade.Body;
  }

  get invulnerable(): boolean {
    return this.scene.time.now < this.invulnerableUntil;
  }

  update(time: number): void {
    const body = this.body;
    const ctl = this.readControls();
    const onGround = body.blocked.down || body.touching.down;
    if (onGround) {
      this.lastGroundedAt = time;
      this.jumping = false;
    }
    const stunned = time < this.hurtUntil;

    if (!stunned) {
      if (ctl.left === ctl.right) body.setAccelerationX(0);
      else body.setAccelerationX(ctl.left ? -PLAYER.ACCEL : PLAYER.ACCEL);
      if (ctl.left !== ctl.right) this.sprite.setFlipX(ctl.left);
    } else {
      body.setAccelerationX(0);
    }

    if (ctl.jumpPressed) this.jumpQueuedAt = time;
    const canJump = time - this.lastGroundedAt <= PLAYER.COYOTE_MS && !this.jumping;
    if (!stunned && canJump && time - this.jumpQueuedAt <= PLAYER.JUMP_BUFFER_MS) {
      body.setVelocityY(PLAYER.JUMP_VELOCITY);
      this.jumping = true;
      this.jumpQueuedAt = -Infinity;
      playSfx(this.scene, 'sfx_jump', 0.4);
    }
    // Releasing jump early cuts the rise: short hop vs full jump.
    if (this.jumping && !ctl.jumpDown && body.velocity.y < 0) {
      body.setVelocityY(body.velocity.y * PLAYER.JUMP_CUT);
      this.jumping = false;
    }

    this.animate(onGround, stunned);
    this.sprite.setAlpha(this.invulnerable ? (Math.floor(time / 80) % 2 ? 0.35 : 1) : 1);
  }

  private animate(onGround: boolean, stunned: boolean): void {
    const s = this.sprite;
    if (stunned) {
      s.anims.stop();
      s.setTexture('player_hit');
    } else if (!onGround) {
      s.anims.stop();
      s.setTexture('player_jump');
    } else if (Math.abs(this.body.velocity.x) > 20) {
      s.anims.play(ANIMS.PLAYER_WALK, true);
    } else {
      s.anims.stop();
      s.setTexture('player_idle');
    }
  }

  // Record a respawn point while standing on solid ground away from edges.
  rememberSafeSpot(isSafe: boolean): void {
    if (isSafe && this.body.blocked.down) this.lastSafe.set(this.sprite.x, this.sprite.y - 4);
  }

  bounce(): void {
    this.body.setVelocityY(PLAYER.STOMP_BOUNCE);
    this.jumping = true;
  }

  // Returns false when already invulnerable (hit ignored).
  hurt(fromX: number): boolean {
    if (this.invulnerable) return false;
    const now = this.scene.time.now;
    this.invulnerableUntil = now + PLAYER.INVULNERABLE_MS;
    this.hurtUntil = now + 350;
    const dir = this.sprite.x < fromX ? -1 : 1;
    this.body.setVelocity(dir * PLAYER.HURT_KNOCKBACK_X, PLAYER.HURT_KNOCKBACK_Y);
    playSfx(this.scene, 'sfx_hurt');
    return true;
  }

  respawn(): void {
    // body.reset moves sprite AND body (including its previous-frame
    // position). setPosition alone leaves the body's prev position deep in
    // the pit, and the next ground collision resolves from below — embedding
    // the player inside the ground tile.
    this.body.reset(this.lastSafe.x, this.lastSafe.y);
    this.body.setAcceleration(0, 0);
    this.invulnerableUntil = this.scene.time.now + PLAYER.INVULNERABLE_MS;
  }
}
