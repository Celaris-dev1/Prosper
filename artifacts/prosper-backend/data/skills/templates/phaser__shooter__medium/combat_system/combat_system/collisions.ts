import Phaser from 'phaser';
import { COMBAT, clampFinite } from './constants';

export type CombatEntity = Phaser.GameObjects.Sprite & {
  body: Phaser.Physics.Arcade.Body;
};

export interface HitResolution {
  projectile: CombatEntity | null;
  target: CombatEntity | null;
  /** False when either side died mid-frame and the hit must be ignored. */
  valid: boolean;
}

/**
 * Null-safe overlap resolution. Verifies both objects are still active,
 * belong to this scene, and that the projectile has not already resolved
 * a hit (prevents double-damage from the same projectile in one frame).
 */
export function resolveHit(
  a: unknown,
  b: unknown,
  projectileGroup: Phaser.Physics.Arcade.Group,
): HitResolution {
  const aObj = a as CombatEntity | null;
  const bObj = b as CombatEntity | null;
  if (!isLive(aObj) || !isLive(bObj)) {
    return { projectile: null, target: null, valid: false };
  }
  const aIsProjectile = projectileGroup.contains(aObj);
  const bIsProjectile = projectileGroup.contains(bObj);
  let projectile: CombatEntity | null = null;
  let target: CombatEntity | null = null;
  if (aIsProjectile && !bIsProjectile) {
    projectile = aObj;
    target = bObj;
  } else if (bIsProjectile && !aIsProjectile) {
    projectile = bObj;
    target = aObj;
  } else {
    // Both or neither in the projectile group: ambiguous, ignore.
    return { projectile: null, target: null, valid: false };
  }
  // Double-hit guard: a projectile that already resolved a hit is dead.
  if (projectile.getData('hitResolved') === true) {
    return { projectile, target: null, valid: false };
  }
  projectile.setData('hitResolved', true);
  return { projectile, target, valid: true };
}

/** True when the object is active, has a scene, and has an enabled body. */
export function isLive(obj: unknown): obj is CombatEntity {
  const s = obj as CombatEntity | null | undefined;
  if (!s || !s.active) return false;
  const sprite = s as unknown as Phaser.GameObjects.Sprite;
  if (!sprite.scene) return false;
  const body = sprite.body as Phaser.Physics.Arcade.Body | null;
  if (!body || !body.enable) return false;
  return true;
}

/**
 * Cull projectiles that drifted beyond the arena bounds (orphaned shots).
 * Returns the list of culled projectiles so callers can play effects.
 */
export function cullOutOfBounds(
  group: Phaser.Physics.Arcade.Group,
  bounds: { left: number; top: number; right: number; bottom: number },
  out: CombatEntity[] = [],
): CombatEntity[] {
  out.length = 0;
  const m = COMBAT.PROJECTILE_CULL_MARGIN;
  const left = clampFinite(bounds.left, -100000, 100000, 0) - m;
  const top = clampFinite(bounds.top, -100000, 100000, 0) - m;
  const right = clampFinite(bounds.right, -100000, 100000, 0) + m;
  const bottom = clampFinite(bounds.bottom, -100000, 100000, 0) + m;
  group.getChildren().forEach((child) => {
    const p = child as CombatEntity;
    if (!p.active) return;
    if (p.x < left || p.x > right || p.y < top || p.y > bottom) out.push(p);
  });
  return out;
}