import Phaser from 'phaser';
import { COMBAT, clampFinite } from './constants';

export interface ProjectilePoolOptions {
  /** Scene that owns the physics world. */
  scene: Phaser.Scene;
  /** Loaded texture key for the projectile sprite. */
  texture: string;
  /** Hard cap on simultaneously live projectiles. */
  maxSize?: number;
  /** Render depth for projectiles. */
  depth?: number;
  /** Damage applied by each projectile from this pool. */
  damage?: number;
}

/**
 * Object pool for physics projectiles.
 *
 * Uses a Phaser arcade group with `classType: Phaser.Physics.Arcade.Image`
 * and `maxSize`, so dead members are recycled instead of re-allocated,
 * preventing GC churn during heavy fire.
 *
 * Each pooled projectile carries:
 *   - data 'damage'  : damage it applies on hit (from constants)
 *   - data 'spent'   : true once it has already damaged something —
 *                      overlap pairs can fire twice in one frame, and the
 *                      spent flag prevents double-damage.
 */
export class ProjectilePool {
  readonly scene: Phaser.Scene;
  readonly group: Phaser.Physics.Arcade.Group;
  readonly texture: string;
  readonly damage: number;
  readonly maxSize: number;
  private readonly depth: number;

  constructor(options: ProjectilePoolOptions) {
    this.scene = options.scene;
    this.texture = options.texture;
    this.damage = clampFinite(options.damage ?? COMBAT.PLAYER_DAMAGE, 0, 100);
    this.maxSize = Math.max(1, Math.floor(options.maxSize ?? COMBAT.POOL_MAX_SIZE));
    this.depth = clampFinite(options.depth ?? 5, -100, 100);

    this.group = options.scene.physics.add.group({
      allowGravity: false,
      runChildUpdate: false,
      maxSize: this.maxSize,
    });
  }

  /** Total members ever created (pool high-water mark). */
  get createdCount(): number {
    return this.group.getLength();
  }

  /** Number of currently active (live) projectiles. */
  get activeCount(): number {
    return this.countActive(true);
  }

  private countActive(value: boolean): number {
    let n = 0;
    this.group.children.each((child: any) => {
      if (!!child.active === value) n++;
      return true;
    });
    return n;
  }

  /**
   * Acquire a projectile from the pool, positioned at (x, y) with velocity
   * (vx, vy). Returns null when the pool is exhausted (rate limiting and
   * maxSize should make this rare; callers must null-check).
   */
  acquire(x: number, y: number, vx: number, vy: number): Phaser.Physics.Arcade.Image | null {
    if (!Number.isFinite(x) || !Number.isFinite(y)) return null;
    const member: any = this.group.get(x, y, this.texture);
    if (!member || !member.body) return null;

    // Group.add has already applied body defaults; now configure the shot.
    member.setActive(true).setVisible(true);
    member.setDepth(this.depth);
    member.setData('damage', this.damage);
    member.setData('spent', false);
    member.setData('pool', this);

    const body = member.body as Phaser.Physics.Arcade.Body;
    body.enable = true;
    body.allowGravity = false;
    const w = Math.max(4, (member.width || 16) * COMBAT.BODY_SCALE);
    const h = Math.max(4, (member.height || 16) * COMBAT.BODY_SCALE);
    body.setSize(w, h, true);
    member.setVelocity(
      Number.isFinite(vx) ? vx : 0,
      Number.isFinite(vy) ? vy : 0,
    );
    member.setCollideWorldBounds(false);
    return member as Phaser.Physics.Arcade.Image;
  }

  /**
   * Return a projectile to the pool. Safe to call multiple times and safe
   * to call on an already-destroyed object (null-safe hit resolution).
   */
  release(projectile: Phaser.Physics.Arcade.Image | any | null | undefined): void {
    if (!projectile || typeof projectile !== 'object') return;
    if (projectile.data) projectile.setData('spent', true);
    if (projectile.body) {
      projectile.body.enable = false;
      projectile.setVelocity(0, 0);
    }
    if (typeof projectile.setActive === 'function') {
      projectile.setActive(false);
      projectile.setVisible(false);
    }
  }

  /**
   * Kill every active projectile that has left the arena bounds (expanded
   * by margin). Prevents orphaned projectiles drifting forever.
   */
  killOutOfBounds(
    rect: { left: number; top: number; right: number; bottom: number },
    margin: number = COMBAT.OUT_OF_BOUNDS_MARGIN,
  ): number {
    let killed = 0;
    const dead: any[] = [];
    this.group.children.each((child: any) => {
      if (!child.active) return true;
      const x = child.x;
      const y = child.y;
      if (
        x < rect.left - margin || x > rect.right + margin ||
        y < rect.top - margin || y > rect.bottom + margin
      ) {
        dead.push(child);
      }
      return true;
    });
    for (const p of dead) {
      this.release(p);
      killed++;
    }
    return killed;
  }

  /** Release every live projectile (used on wave transition / scene shutdown). */
  releaseAll(): void {
    const live: any[] = [];
    this.group.children.each((child: any) => {
      if (child.active) live.push(child);
      return true;
    });
    for (const p of live) this.release(p);
  }

  /** Destroy the underlying group and all members. */
  destroy(): void {
    this.group.destroy(true);
  }
}