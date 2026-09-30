/**
 * PickupManager: owns the pickup group, rolls drops on enemy kills,
 * spawns health pickups (capped, nudged out of walls), runs magnet/despawn
 * updates, and handles collection against the player.
 */
import Phaser from 'phaser';
import { PICKUP } from './constants';
import { DropTable } from './drop_table';
import { HealthPickup } from './HealthPickup';
import { PickupEffects } from './effects';

export interface PickupManagerOptions {
  /** Arena playfield bounds [left, top, right, bottom] for wall nudging. */
  bounds?: { left: number; top: number; right: number; bottom: number };
  /** Wall rectangles to avoid when spawning (x, y, width, height). */
  wallRects?: Array<{ x: number; y: number; width: number; height: number }>;
  /** Player object (must expose x, y, and a heal/health interface). */
  player?: any;
  /** Custom drop table entries. */
  dropTable?: import('./constants').DropEntry[];
}

export class PickupManager {
  readonly scene: Phaser.Scene;
  readonly group: Phaser.Physics.Arcade.Group;
  readonly dropTable: DropTable;
  readonly effects: PickupEffects;
  readonly pickups: HealthPickup[] = [];
  player: any;
  bounds: { left: number; top: number; right: number; bottom: number };
  wallRects: Array<{ x: number; y: number; width: number; height: number }>;
  totalCollected = 0;
  totalDropped = 0;

  constructor(scene: Phaser.Scene, options: PickupManagerOptions = {}) {
    this.scene = scene;
    this.player = options.player ?? null;
    this.dropTable = new DropTable(options.dropTable);
    this.effects = new PickupEffects(scene);
    const w = Number(scene.scale?.width) || 960;
    const h = Number(scene.scale?.height) || 640;
    this.bounds = options.bounds ?? { left: 24, top: 24, right: w - 24, bottom: h - 24 };
    this.wallRects = (options.wallRects ?? []).filter(
      (r) => r && Number.isFinite(r.x) && Number.isFinite(r.y) && Number.isFinite(r.width) && Number.isFinite(r.height)
    );
    this.group = scene.physics.add.group({ allowGravity: false, runChildUpdate: false });
  }

  setPlayer(player: any): void {
    this.player = player;
  }

  setBounds(bounds: { left: number; top: number; right: number; bottom: number }): void {
    if (
      bounds &&
      Number.isFinite(bounds.left) &&
      Number.isFinite(bounds.top) &&
      Number.isFinite(bounds.right) &&
      Number.isFinite(bounds.bottom) &&
      bounds.right > bounds.left &&
      bounds.bottom > bounds.top
    ) {
      this.bounds = bounds;
    }
  }

  setWallRects(rects: Array<{ x: number; y: number; width: number; height: number }>): void {
    this.wallRects = (rects ?? []).filter(
      (r) => r && Number.isFinite(r.x) && Number.isFinite(r.y) && Number.isFinite(r.width) && Number.isFinite(r.height)
    );
  }

  /** Roll the drop table for a killed enemy; spawns a pickup if it hits. */
  rollDropFor(enemyType: string, x: number, y: number, rng: () => number = Math.random): HealthPickup | null {
    if (!this.dropTable.roll(enemyType, rng)) return null;
    return this.spawn(x, y);
  }

  /** Spawn a health pickup at (x, y), nudged out of walls and capped. */
  spawn(x: number, y: number): HealthPickup | null {
    // Cap active pickups: refuse (drop on the floor) when full.
    if (this.pickups.length >= PICKUP.MAX_ACTIVE) return null;

    const pos = this.nudgeToValidPosition(Number(x), Number(y));
    if (!pos) return null;

    const sprite = this.scene.physics.add.image(pos.x, pos.y, PICKUP.TEXTURE) as Phaser.Physics.Arcade.Image;
    this.group.add(sprite); // add to group BEFORE setting velocity (group applies body defaults)
    const pickup = new HealthPickup(sprite, this.scene);
    this.pickups.push(pickup);
    this.totalDropped += 1;

    // Small scatter so simultaneous drops don't stack in one spot.
    const angle = this.scene.time.now * 0.01 + this.pickups.length * 1.7;
    sprite.setVelocity(
      Math.cos(angle) * PICKUP.SCATTER_SPEED,
      Math.sin(angle) * PICKUP.SCATTER_SPEED
    );
    sprite.setCollideWorldBounds(false);
    return pickup;
  }

  /**
   * Nudge a spawn position out of any wall rectangle and inside the arena
   * bounds. Returns null if no valid spot can be found.
   */
  private nudgeToValidPosition(x: number, y: number): { x: number; y: number } | null {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    let px = Phaser.Math.Clamp(x, this.bounds.left, this.bounds.right);
    let py = Phaser.Math.Clamp(y, this.bounds.top, this.bounds.bottom);

    const margin = 20;
    for (const wall of this.wallRects) {
      const inside =
        px > wall.x - margin &&
        px < wall.x + wall.width + margin &&
        py > wall.y - margin &&
        py < wall.y + wall.height + margin;
      if (!inside) continue;
      // Push to the nearest edge of the wall (plus margin).
      const dl = Math.abs(px - (wall.x - margin));
      const dr = Math.abs(wall.x + wall.width + margin - px);
      const dt = Math.abs(py - (wall.y - margin));
      const db = Math.abs(wall.y + wall.height + margin - py);
      const min = Math.min(dl, dr, dt, db);
      if (min === dl) px = wall.x - margin;
      else if (min === dr) px = wall.x + wall.width + margin;
      else if (min === dt) py = wall.y - margin;
      else py = wall.y + wall.height + margin;
    }

    px = Phaser.Math.Clamp(px, this.bounds.left, this.bounds.right);
    py = Phaser.Math.Clamp(py, this.bounds.top, this.bounds.bottom);
    return { x: px, y: py };
  }

  /** Wire overlap collection against the player sprite. */
  connectPlayer(player: any = this.player): void {
    if (!player) return;
    this.player = player;
    this.scene.physics.add.overlap(this.group, player, (_pickupSprite: any, playerObj: any) => {
      // Overlap order can vary; identify the pickup sprite by its data tag.
      const a = _pickupSprite as Phaser.Physics.Arcade.Image;
      const b = playerObj as Phaser.Physics.Arcade.Image;
      const pickupSprite = a?.getData?.('pickup') ? a : b?.getData?.('pickup') ? b : null;
      const target = pickupSprite === a ? b : a;
      if (pickupSprite && target === player) {
        this.collect(pickupSprite.getData('pickup') as HealthPickup);
      }
    });
  }

  /** Collect a pickup: heal the player (unless at full health, per design), fire effects. */
  collect(pickup: HealthPickup): void {
    if (!pickup || !pickup.active) return;
    const px = pickup.x;
    const py = pickup.y;
    pickup.collect();
    this.remove(pickup);

    const player = this.player;
    const atFullHealth =
      player &&
      typeof player.isFullHealth === 'function'
        ? Boolean(player.isFullHealth())
        : player &&
          Number.isFinite(player.health) &&
          Number.isFinite(player.maxHealth) &&
          player.health >= player.maxHealth;

    if (atFullHealth && !PICKUP.COLLECT_AT_FULL_HEALTH) {
      // Design says ignore at full health: still consume the pickup silently.
      return;
    }

    if (player && typeof player.heal === 'function') {
      player.heal(PICKUP.HEAL_AMOUNT);
    } else if (player && Number.isFinite(player.health)) {
      const max = Number.isFinite(player.maxHealth) ? player.maxHealth : player.health + PICKUP.HEAL_AMOUNT;
      player.health = Phaser.Math.Clamp(player.health + PICKUP.HEAL_AMOUNT, 0, max);
    }
    this.totalCollected += 1;
    this.effects.collect(px, py);
    this.scene.events.emit('pickup:collected', { x: px, y: py, amount: PICKUP.HEAL_AMOUNT });
  }

  private remove(pickup: HealthPickup): void {
    const i = this.pickups.indexOf(pickup);
    if (i >= 0) this.pickups.splice(i, 1);
  }

  /** Per-frame update: magnet, despawn, and proximity collection. */
  update(time: number, _delta: number): void {
    const px = Number(this.player?.x);
    const py = Number(this.player?.y);
    const hasPlayer = Number.isFinite(px) && Number.isFinite(py);

    for (let i = this.pickups.length - 1; i >= 0; i--) {
      const pickup = this.pickups[i];
      if (hasPlayer) {
        if (!pickup.update(time, px, py)) {
          if (pickup.despawned || pickup.collected) this.remove(pickup);
          continue;
        }
        if (pickup.isWithinCollectRange(px, py)) {
          this.collect(pickup);
        }
      } else if (!pickup.active) {
        this.remove(pickup);
      }
    }
  }

  /** Clear all pickups (e.g. on wave clear or scene shutdown). */
  clear(): void {
    for (const p of this.pickups) p.destroy();
    this.pickups.length = 0;
  }

  get activeCount(): number {
    return this.pickups.length;
  }

  destroy(): void {
    this.clear();
    this.group.destroy(true);
  }
}