import Phaser from 'phaser';

export type PlayerAnimationState = 'idle' | 'moving' | 'firing' | 'damaged' | 'dead';

export interface PlayerControllerOptions {
  scene: Phaser.Scene;
  x: number;
  y: number;
  speed?: number;
  bounds?: Phaser.Geom.Rectangle;
  fireCooldownMs?: number;
  onFire?: (x: number, y: number) => void;
}

/** Pure helpers exported so they can be unit-tested without a live Phaser game. */
export const PlayerLogic = {
  clampToBounds(value: number, min: number, max: number): number {
    if (max < min) return min;
    return Phaser.Math.Clamp(value, min, max);
  },
  buildDirection(
    left: boolean, right: boolean, up: boolean, down: boolean,
  ): Phaser.Math.Vector2 {
    const v = new Phaser.Math.Vector2(Number(right) - Number(left), Number(down) - Number(up));
    if (v.lengthSq() > 0) v.normalize();
    return v;
  },
  nextAnimationState(
    current: PlayerAnimationState,
    isMoving: boolean,
    isFiring: boolean,
    damagedUntil: number,
    now: number,
  ): PlayerAnimationState {
    if (current === 'dead') return 'dead';
    if (current === 'damaged' && now < damagedUntil) return 'damaged';
    if (isFiring) return 'firing';
    return isMoving ? 'moving' : 'idle';
  },
  validPositive(value: number, name: string): number {
    if (!Number.isFinite(value) || value <= 0) {
      throw new RangeError(`${name} must be a finite positive number.`);
    }
    return value;
  },
};

export class PlayerController {
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly thruster: Phaser.GameObjects.Image;
  readonly cursors: Phaser.Types.Input.Keyboard.CursorKeys;
  readonly keys: Record<'W' | 'A' | 'S' | 'D', Phaser.Input.Keyboard.Key>;

  state: PlayerAnimationState = 'idle';

  private readonly scene: Phaser.Scene;
  private readonly speed: number;
  private readonly bounds: Phaser.Geom.Rectangle;
  private readonly fireCooldownMs: number;
  private readonly onFire?: (x: number, y: number) => void;
  private fireElapsed = 0;
  private damagedUntil = 0;
  private destroyed = false;

  constructor(options: PlayerControllerOptions) {
    const keyboard = options.scene.input.keyboard;
    if (!keyboard) {
      throw new Error('PlayerController requires an active keyboard input plugin.');
    }
    if (!options.scene.textures.exists('player_ship')) {
      throw new Error('The player_ship texture must be loaded before creating PlayerController.');
    }

    this.scene = options.scene;
    this.speed = PlayerLogic.validPositive(options.speed ?? 320, 'speed');
    this.fireCooldownMs = PlayerLogic.validPositive(options.fireCooldownMs ?? 180, 'fireCooldownMs');
    this.onFire = options.onFire;
    this.bounds = options.bounds ?? new Phaser.Geom.Rectangle(
      0, 0, options.scene.scale.width, options.scene.scale.height,
    );

    if (this.bounds.width <= 0 || this.bounds.height <= 0) {
      throw new RangeError('Player bounds must have positive width and height.');
    }

    this.sprite = options.scene.physics.add.image(options.x, options.y, 'player_ship');
    this.sprite.setCollideWorldBounds(true);
    this.sprite.setDamping(true).setDrag(0.88).setMaxVelocity(this.speed);
    this.sprite.setDepth(10);
    this.sprite.setData('animationState', this.state);

    this.thruster = options.scene.add.image(options.x, options.y + 39, 'thruster')
      .setDepth(9)
      .setOrigin(0.5, 0);
    this.thruster.setVisible(false);

    this.cursors = keyboard.createCursorKeys();
    this.keys = keyboard.addKeys('W,A,S,D') as Record<
      'W' | 'A' | 'S' | 'D', Phaser.Input.Keyboard.Key
    >;

    options.scene.cameras.main.startFollow(this.sprite, false, 0.12, 0.12);
    options.scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  update(delta: number): void {
    if (this.destroyed || !this.sprite.active) return;

    const elapsed = Phaser.Math.Clamp(Number.isFinite(delta) ? delta : 0, 0, 100);
    this.fireElapsed += elapsed;

    if (this.state === 'damaged' && this.scene.time.now >= this.damagedUntil) {
      this.setState('idle');
      this.sprite.clearTint();
    }

    if (this.state === 'dead') {
      this.sprite.setVelocity(0, 0);
      return;
    }

    const left = this.cursors.left?.isDown || this.keys.A.isDown;
    const right = this.cursors.right?.isDown || this.keys.D.isDown;
    const up = this.cursors.up?.isDown || this.keys.W.isDown;
    const down = this.cursors.down?.isDown || this.keys.S.isDown;

    const direction = PlayerLogic.buildDirection(left, right, up, down);
    const isMoving = direction.lengthSq() > 0;

    if (isMoving) {
      this.sprite.setVelocity(direction.x * this.speed, direction.y * this.speed);
    } else {
      this.sprite.setVelocity(0, 0);
    }

    this.sprite.x = PlayerLogic.clampToBounds(
      this.sprite.x,
      this.bounds.left + this.sprite.displayWidth / 2,
      this.bounds.right - this.sprite.displayWidth / 2,
    );
    this.sprite.y = PlayerLogic.clampToBounds(
      this.sprite.y,
      this.bounds.top + this.sprite.displayHeight / 2,
      this.bounds.bottom - this.sprite.displayHeight / 2,
    );

    const firing = this.scene.input.keyboard?.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE).isDown;
    if (firing && this.fireElapsed >= this.fireCooldownMs) {
      this.fireElapsed = 0;
      this.onFire?.(this.sprite.x, this.sprite.y - this.sprite.displayHeight / 2);
      if (this.state !== 'damaged') this.setState('firing');
    } else if (this.state !== 'damaged') {
      this.setState(isMoving ? 'moving' : 'idle');
    }

    this.thruster.setPosition(this.sprite.x, this.sprite.y + this.sprite.displayHeight * 0.34);
    this.thruster.setVisible(isMoving);
    this.thruster.setAlpha(isMoving ? 0.75 + Math.random() * 0.25 : 0);
  }

  takeDamage(durationMs = 350): void {
    if (this.destroyed || this.state === 'dead') return;
    const duration = PlayerLogic.validPositive(durationMs, 'durationMs');
    this.damagedUntil = this.scene.time.now + duration;
    this.setState('damaged');
    this.sprite.setTint(0xff7777);
  }

  kill(): void {
    if (this.destroyed) return;
    this.setState('dead');
    this.sprite.setVelocity(0, 0);
    this.thruster.setVisible(false);
    this.sprite.disableBody(true, false);
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
    this.thruster.destroy();
  }

  private setState(next: PlayerAnimationState): void {
    if (this.state === next) return;
    this.state = next;
    this.sprite.setData('animationState', next);
  }
}