import Phaser from 'phaser';
import { PLAYER } from './constants';

export interface TurretOptions {
  scene: Phaser.Scene;
  /** Object the turret sits on; turret follows its position each frame. */
  chassis: Phaser.GameObjects.Image;
  /** Called with muzzle world coordinates when a shot is fired. */
  onFire?: (x: number, y: number, angle: number) => void;
  /** Cooldown override in ms; defaults to PLAYER.FIRE_COOLDOWN_MS. */
  cooldownMs?: number;
}

/**
 * Mouse-aimed turret, rotationally independent of the chassis.
 * Uses the loaded 'laser_player' texture as the barrel visual.
 */
export class PlayerTurret {
  private readonly scene: Phaser.Scene;
  private readonly chassis: Phaser.GameObjects.Image;
  private readonly onFire?: (x: number, y: number, angle: number) => void;
  private readonly cooldownMs: number;
  readonly sprite: Phaser.GameObjects.Image;
  private angle = -Math.PI / 2;
  private cooldownRemaining = 0;
  private destroyed = false;

  constructor(options: TurretOptions) {
    this.scene = options.scene;
    this.chassis = options.chassis;
    this.onFire = options.onFire;
    const cd = options.cooldownMs ?? PLAYER.FIRE_COOLDOWN_MS;
    this.cooldownMs = Number.isFinite(cd) && cd > 0 ? cd : PLAYER.FIRE_COOLDOWN_MS;

    if (!options.scene.textures.exists('laser_player')) {
      throw new Error("The 'laser_player' texture must be loaded before creating PlayerTurret.");
    }

    this.sprite = options.scene.add
      .image(options.chassis.x, options.chassis.y, 'laser_player')
      .setDepth(PLAYER.DEPTH_TURRET)
      .setScale(0.55)
      .setAlpha(0.9);

    options.scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    options.scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  get currentAngle(): number {
    return this.angle;
  }

  get readyToFire(): boolean {
    return this.cooldownRemaining <= 0;
  }

  /**
   * Aim toward a world point and fire if requested.
   * Returns true if a shot was fired this frame.
   */
  update(delta: number, aimX: number | null, aimY: number | null, wantFire: boolean): boolean {
    if (this.destroyed || !this.sprite.active) return false;

    const dt = Phaser.Math.Clamp(Number.isFinite(delta) ? delta : 0, 0, 100) / 1000;
    this.cooldownRemaining = Math.max(0, this.cooldownRemaining - delta);

    // Track chassis position.
    this.sprite.setPosition(this.chassis.x, this.chassis.y);

    // Aim: rotate toward pointer if provided.
    if (aimX !== null && aimY !== null && Number.isFinite(aimX) && Number.isFinite(aimY)) {
      const target = Math.atan2(aimY - this.chassis.y, aimX - this.chassis.x);
      if (PLAYER.TURRET_TURN_RATE > 0) {
        this.angle = Phaser.Math.Angle.RotateTo(
          this.angle,
          target,
          PLAYER.TURRET_TURN_RATE * dt,
        );
      } else {
        this.angle = target;
      }
      this.sprite.setRotation(this.angle);
    }

    if (wantFire && this.cooldownRemaining <= 0) {
      this.cooldownRemaining = this.cooldownMs;
      const muzzle = PLAYER.TURRET_MUZZLE_OFFSET;
      const mx = this.chassis.x + Math.cos(this.angle) * muzzle;
      const my = this.chassis.y + Math.sin(this.angle) * muzzle;
      this.onFire?.(mx, my, this.angle);
      return true;
    }
    return false;
  }

  /** Muzzle world position for the current aim angle. */
  getMuzzle(out?: Phaser.Math.Vector2): Phaser.Math.Vector2 {
    const result = out ?? new Phaser.Math.Vector2();
    return result.set(
      this.chassis.x + Math.cos(this.angle) * PLAYER.TURRET_MUZZLE_OFFSET,
      this.chassis.y + Math.sin(this.angle) * PLAYER.TURRET_MUZZLE_OFFSET,
    );
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
  }
}