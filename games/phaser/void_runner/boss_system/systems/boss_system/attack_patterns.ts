import Phaser from 'phaser';
import {
  BOSS_LASER_TEXTURE,
  BOSS_LIMITS,
  BOSS_STATS,
  clampFinite,
} from './constants';

export interface AttackContext {
  /** Scene firing the pattern. */
  scene: Phaser.Scene;
  /** Boss x position. */
  x: number;
  /** Boss y position. */
  y: number;
  /** Optional target (player) to aim at. */
  target?: { x: number; y: number } | null;
  /** Group that receives spawned projectiles (velocity-safe). */
  projectileGroup: Phaser.Physics.Arcade.Group;
  /** RNG, injectable for tests. */
  rng?: () => number;
}

export interface AttackPattern {
  id: string;
  /** Spawn projectiles for this pattern; returns the spawned shots. */
  fire(ctx: AttackContext): Phaser.Physics.Arcade.Image[];
}

function spawnShot(
  ctx: AttackContext,
  angle: number,
  speed: number,
): Phaser.Physics.Arcade.Image | null {
  const group = ctx.projectileGroup;
  if (!group || group.getLength() >= BOSS_LIMITS.maxActiveProjectiles) return null;
  const shot = ctx.scene.physics.add.image(ctx.x, ctx.y, BOSS_LASER_TEXTURE) as Phaser.Physics.Arcade.Image;
  // Add to group BEFORE setting velocity so group body defaults apply first.
  group.add(shot);
  const body = shot.body as Phaser.Physics.Arcade.Body;
  if (body) body.allowGravity = false;
  shot.setActive(true).setVisible(true).setDepth(5);
  shot.setData('damage', BOSS_STATS.projectileDamage);
  shot.setData('source', 'boss');
  shot.setVelocity(Math.cos(angle) * speed, Math.sin(angle) * speed);
  shot.setCollideWorldBounds(false);
  return shot;
}

/** Single shot aimed at the player (straight down if no target). */
export const aimedShot: AttackPattern = {
  id: 'aimed_shot',
  fire(ctx: AttackContext): Phaser.Physics.Arcade.Image[] {
    const speed = BOSS_STATS.projectileSpeed;
    let angle = Math.PI / 2; // downward
    if (ctx.target && Number.isFinite(ctx.target.x) && Number.isFinite(ctx.target.y)) {
      angle = Phaser.Math.Angle.Between(ctx.x, ctx.y, ctx.target.x, ctx.target.y);
    }
    const shot = spawnShot(ctx, angle, speed);
    return shot ? [shot] : [];
  },
};

/** Fan of shots spread around the aim direction. */
export function makeSpreadShot(count: number, spreadRad: number): AttackPattern {
  const n = Math.round(clampFinite(count, BOSS_LIMITS.minProjectilesPerVolley, BOSS_LIMITS.maxProjectilesPerVolley, 3));
  const spread = clampFinite(spreadRad, 0.05, Math.PI, Math.PI / 3);
  return {
    id: 'spread_shot',
    fire(ctx: AttackContext): Phaser.Physics.Arcade.Image[] {
      const out: Phaser.Physics.Arcade.Image[] = [];
      let base = Math.PI / 2;
      if (ctx.target && Number.isFinite(ctx.target.x) && Number.isFinite(ctx.target.y)) {
        base = Phaser.Math.Angle.Between(ctx.x, ctx.y, ctx.target.x, ctx.target.y);
      }
      const step = n > 1 ? spread / (n - 1) : 0;
      const start = base - spread / 2;
      for (let i = 0; i < n; i++) {
        const shot = spawnShot(ctx, start + step * i, BOSS_STATS.projectileSpeed);
        if (shot) out.push(shot);
      }
      return out;
    },
  };
}

export const spreadShot: AttackPattern = makeSpreadShot(5, Math.PI / 3);

/** Radial burst of shots in all directions (phase 3 signature). */
export const radialBurst: AttackPattern = {
  id: 'radial_burst',
  fire(ctx: AttackContext): Phaser.Physics.Arcade.Image[] {
    const out: Phaser.Physics.Arcade.Image[] = [];
    const count = 12;
    const offset = (ctx.rng ? ctx.rng() : Math.random()) * (Math.PI * 2 / count);
    for (let i = 0; i < count; i++) {
      const shot = spawnShot(ctx, offset + (i * Math.PI * 2) / count, BOSS_STATS.projectileSpeed * 0.9);
      if (shot) out.push(shot);
    }
    return out;
  },
};

/** Registry of available patterns by id. */
export const ATTACK_PATTERNS: Record<string, AttackPattern> = {
  [aimedShot.id]: aimedShot,
  [spreadShot.id]: spreadShot,
  [radialBurst.id]: radialBurst,
};

/** Look up a pattern by id; returns null for unknown ids. */
export function getPattern(id: string): AttackPattern | null {
  return Object.prototype.hasOwnProperty.call(ATTACK_PATTERNS, id) ? ATTACK_PATTERNS[id] : null;
}

/** Destroy projectiles that have left the play field (plus margin). */
export function cullOutOfBounds(
  group: Phaser.Physics.Arcade.Group,
  width: number,
  height: number,
  margin: number = BOSS_LIMITS.outOfBoundsMargin,
): number {
  if (!group) return 0;
  let culled = 0;
  group.children.each((shot: Phaser.Physics.Arcade.Image) => {
    if (!shot.active) return;
    if (
      shot.y < -margin || shot.y > height + margin ||
      shot.x < -margin || shot.x > width + margin
    ) {
      shot.destroy();
      culled++;
    }
    return true;
  });
  return culled;
}