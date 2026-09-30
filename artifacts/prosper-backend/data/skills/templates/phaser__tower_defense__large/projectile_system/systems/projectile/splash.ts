/**
 * Splash damage resolution for cannonball projectiles.
 *
 * Applies area damage around an impact point. Enemies that are already dead
 * (hp <= 0 or flagged not alive) are ignored, and malformed enemy references
 * are skipped safely rather than crashing the frame loop.
 */

export const SPLASH_DEFAULT_RADIUS = 64;
export const SPLASH_MIN_RADIUS = 1;
export const SPLASH_MAX_RADIUS = 512;
export const SPLASH_FALLOFF_MIN = 0.25;

export interface SplashTarget {
  x: number;
  y: number;
  hp: number;
  alive?: boolean;
  takeDamage?: (amount: number) => void;
}

export interface SplashOptions {
  radius?: number;
  falloff?: boolean;
  minFactor?: number;
}

export interface SplashHit {
  target: SplashTarget;
  distance: number;
  damage: number;
}

export interface SplashResult {
  hits: SplashHit[];
  totalDamage: number;
  radius: number;
}

function isFiniteNumber(v: unknown): v is number {
  return typeof v === 'number' && Number.isFinite(v);
}

/** Squared euclidean distance between a target and the impact point. */
export function distanceSq(target: SplashTarget, x: number, y: number): number {
  const dx = (target.x ?? 0) - x;
  const dy = (target.y ?? 0) - y;
  return dx * dx + dy * dy;
}

/** True when the target is a live enemy worth damaging. */
export function isDamageableTarget(target: unknown): target is SplashTarget {
  if (target === null || target === undefined || typeof target !== 'object') {
    return false;
  }
  const t = target as Record<string, unknown>;
  if (!isFiniteNumber(t.x) || !isFiniteNumber(t.y)) return false;
  // Dead enemies: explicit alive=false, or non-positive hp.
  if (t.alive === false) return false;
  if (isFiniteNumber(t.hp) && t.hp <= 0) return false;
  return true;
}

/** Clamp a splash radius into sane bounds. */
export function clampSplashRadius(radius: number): number {
  if (!isFiniteNumber(radius)) return SPLASH_DEFAULT_RADIUS;
  return Math.min(SPLASH_MAX_RADIUS, Math.max(SPLASH_MIN_RADIUS, radius));
}

/**
 * Apply splash damage to every live enemy within `radius` of (x, y).
 * Damage falls off linearly from the impact point down to `minFactor`
 * at the rim when falloff is enabled.
 *
 * Returns the list of hits and the total damage dealt; the caller decides
 * how to route damage (direct hp mutation or enemy-system takeDamage).
 */
export function applySplashDamage(
  targets: Iterable<unknown>,
  x: number,
  y: number,
  baseDamage: number,
  options: SplashOptions = {}
): SplashResult {
  const radius = clampSplashRadius(options.radius ?? SPLASH_DEFAULT_RADIUS);
  const falloff = options.falloff !== false;
  const minFactor = isFiniteNumber(options.minFactor)
    ? Math.max(0, Math.min(1, options.minFactor))
    : SPLASH_FALLOFF_MIN;
  const safeDamage = isFiniteNumber(baseDamage) && baseDamage > 0 ? baseDamage : 0;

  const hits: SplashHit[] = [];
  let totalDamage = 0;

  if (!targets || typeof targets[Symbol.iterator] !== 'function') {
    return { hits, totalDamage, radius };
  }

  for (const raw of targets) {
    if (!isDamageableTarget(raw)) continue;
    const target = raw as SplashTarget;
    const dSq = distanceSq(target, x, y);
    if (dSq > radius * radius) continue;

    const distance = Math.sqrt(dSq);
    let factor = 1;
    if (falloff && radius > 0) {
      factor = 1 - (distance / radius) * (1 - minFactor);
    }
    const damage = safeDamage * factor;
    if (damage <= 0) continue;

    hits.push({ target, distance, damage });
    totalDamage += damage;

    // Route through the enemy's own damage API when available so the
    // enemy system can enforce its own caps and death handling.
    if (typeof target.takeDamage === 'function') {
      target.takeDamage(damage);
    } else if (isFiniteNumber(target.hp)) {
      target.hp = Math.max(0, target.hp - damage);
    }
  }

  return { hits, totalDamage, radius };
}