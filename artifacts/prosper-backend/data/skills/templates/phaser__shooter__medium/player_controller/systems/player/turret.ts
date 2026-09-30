import Phaser from 'phaser';
import { PLAYER_CONSTANTS, clampFinite } from './constants';

/**
 * Mouse-aimed turret, fully independent of chassis rotation. The turret
 * sprite is a separate GameObject layered above the tank body; it smoothly
 * rotates toward the pointer's world position and reports a muzzle point
 * and firing angle for the combat system.
 */
export class PlayerTurret {
  readonly sprite: Phaser.GameObjects.Image;

  private readonly scene: Phaser.Scene;
  private aimAngle = -Math.PI / 2; // default: facing up
  private cooldownMs = 180;
  private cooldownElapsed = 0;
  private destroyed = false;

  constructor(scene: Phaser.Scene, x: number, y: number, cooldownMs?: number) {
    this.scene = scene;
    this.cooldownMs = clampFinite(cooldownMs ?? 180, 16, 5000, 180);
    if (!scene.textures.exists(PLAYER_CONSTANTS.TEXTURE_BODY)) {
      throw new Error('PlayerTurret requires the player_ship texture to be preloaded.');
    }
    // The turret reuses the ship texture scaled down, layered above the body.
    this.sprite = scene.add.image(x, y, PLAYER_CONSTANTS.TEXTURE_BODY);
    this.sprite.setScale(0.45);
    this.sprite.setDepth(12);
    this.sprite.setRotation(this.aimAngle + Math.PI / 2); // texture faces up
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.destroy, this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, this.destroy, this);
  }

  /** World-space muzzle point where shots spawn. */
  getMuzzle(): { x: number; y: number; angle: number } {
    const reach = 34;
    return {
      x: this.sprite.x + Math.cos(this.aimAngle) * reach,
      y: this.sprite.y + Math.sin(this.aimAngle) * reach,
      angle: this.aimAngle,
    };
  }

  getAimAngle(): number { return this.aimAngle; }

  canFire(): boolean {
    return !this.destroyed && this.cooldownElapsed >= this.cooldownMs;
  }

  /** Consume the cooldown (called by the tank when a shot is actually fired). */
  consumeCooldown(): void {
    this.cooldownElapsed = 0;
  }

  /**
   * Track the body position and rotate toward the aim point. If aim is null
   * (no mouse data yet), keep the last angle — never snap or NaN.
   */
  update(delta: number, bodyX: number, bodyY: number, aimX: number | null, aimY: number | null): void {
    if (this.destroyed) return;
    const dt = clampFinite(delta, 0, 100);
    this.cooldownElapsed += dt;

    this.sprite.setPosition(bodyX, bodyY + PLAYER_CONSTANTS.TURRET_OFFSET_Y);

    if (aimX !== null && aimY !== null && Number.isFinite(aimX) && Number.isFinite(aimY)) {
      const target = Math.atan2(aimY - this.sprite.y, aimX - this.sprite.x);
      // Shortest-arc lerp toward the target angle.
      let diff = target - this.aimAngle;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      const lerp = clampFinite(PLAYER_CONSTANTS.TURRET_ROTATION_LERP * (dt / 16.666), 0, 1, 0.2);
      this.aimAngle += diff * lerp;
    }

    this.sprite.setRotation(this.aimAngle + Math.PI / 2);
  }

  setVisible(visible: boolean): void {
    this.sprite.setVisible(visible);
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.sprite.destroy();
  }
}