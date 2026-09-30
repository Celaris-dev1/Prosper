/**
 * HealthPickup: a single magnetized, despawning health pickup entity.
 * Wraps a Phaser physics image created by the PickupManager's group.
 */
import Phaser from 'phaser';
import { PICKUP } from './constants';

export class HealthPickup {
  readonly sprite: Phaser.Physics.Arcade.Image;
  readonly spawnedAt: number;
  collected = false;
  despawned = false;

  constructor(
    sprite: Phaser.Physics.Arcade.Image,
    private scene: Phaser.Scene,
    spawnedAt?: number
  ) {
    this.sprite = sprite;
    this.spawnedAt = spawnedAt ?? scene.time.now;
    sprite.setData('pickup', this);
    sprite.setDepth(PICKUP.DEPTH);
    const body = sprite.body as Phaser.Physics.Arcade.Body;
    if (body) {
      body.allowGravity = false;
      body.setSize(
        Math.max(6, sprite.width * PICKUP.BODY_SCALE),
        Math.max(6, sprite.height * PICKUP.BODY_SCALE),
        true
      );
    }
  }

  get x(): number {
    return this.sprite.x;
  }

  get y(): number {
    return this.sprite.y;
  }

  get active(): boolean {
    return this.sprite.active && !this.collected && !this.despawned;
  }

  /**
   * Per-frame update: magnet toward the player when within MAGNET_RADIUS,
   * blink near despawn time, and despawn when the timer expires.
   * Returns false when this pickup should be removed by its manager.
   */
  update(time: number, playerX: number, playerY: number): boolean {
    if (!this.active) return false;

    const age = time - this.spawnedAt;
    if (age >= PICKUP.DESPAWN_MS) {
      this.despawned = true;
      this.sprite.destroy();
      return false;
    }

    // Blink warning in the final BLINK_MS of life.
    const remaining = PICKUP.DESPAWN_MS - age;
    if (remaining < PICKUP.BLINK_MS) {
      const phase = Math.floor(time / 120) % 2 === 0;
      this.sprite.setAlpha(phase ? 0.35 : 1);
    } else if (this.sprite.alpha !== 1) {
      this.sprite.setAlpha(1);
    }

    // Magnet attraction.
    const dx = playerX - this.sprite.x;
    const dy = playerY - this.sprite.y;
    const dist = Math.hypot(dx, dy);
    if (Number.isFinite(dist) && dist <= PICKUP.MAGNET_RADIUS && dist > 0.001) {
      const nx = dx / dist;
      const ny = dy / dist;
      this.sprite.setVelocity(nx * PICKUP.MAGNET_SPEED, ny * PICKUP.MAGNET_SPEED);
    } else {
      // Decelerate scatter drift when outside magnet range.
      const body = this.sprite.body as Phaser.Physics.Arcade.Body | null;
      if (body) {
        body.velocity.x *= 0.96;
        body.velocity.y *= 0.96;
      }
    }
    return true;
  }

  /** True if the pickup is close enough to the player to be collected. */
  isWithinCollectRange(playerX: number, playerY: number): boolean {
    const dist = Math.hypot(playerX - this.sprite.x, playerY - this.sprite.y);
    return Number.isFinite(dist) && dist <= PICKUP.COLLECT_RADIUS;
  }

  /** Mark collected and remove the sprite. */
  collect(): void {
    if (this.collected) return;
    this.collected = true;
    this.sprite.destroy();
  }

  destroy(): void {
    this.collected = true;
    this.despawned = true;
    if (this.sprite.active) this.sprite.destroy();
  }
}