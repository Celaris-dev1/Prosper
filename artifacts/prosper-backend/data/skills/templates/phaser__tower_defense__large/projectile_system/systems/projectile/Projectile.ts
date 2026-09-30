/**
 * Bastion Pass — Projectile & Effects System.
 * Base projectile: travel, per-frame target validation, retarget-or-expire
 * behaviour, damage sourced from shared projectile constants.
 */

/** Shared projectile constants (single source of truth for all damage). */
export const PROJECTILE_CONSTANTS = {
  arrow: {
    damage: 12,
    speed: 420,
    hitRadius: 14,
    maxLifetimeMs: 4000,
  },
  cannonball: {
    damage: 30,
    splashDamage: 22,
    splashRadius: 72,
    speed: 260,
    hitRadius: 18,
    gravity: 380,
    maxLifetimeMs: 5000,
  },
  frostbolt: {
    damage: 6,
    slowFactor: 0.55, // multiplies enemy speed; enemy system clamps stacking
    slowDurationMs: 1800,
    speed: 300,
    hitRadius: 16,
    maxLifetimeMs: 4000,
  },
} as const;

export type ProjectileKind = 'arrow' | 'cannonball' | 'frostbolt';

/** Minimal target contract the enemy system satisfies. */
export interface ProjectileTarget {
  x: number;
  y: number;
  /** False once the enemy is dead/removed. */
  isAlive(): boolean;
  takeDamage(amount: number): void;
  applySlow?(factor: number, durationMs: number): void;
}

export type ProjectileState = 'flying' | 'hit' | 'expired';

export interface ProjectileOptions {
  kind: ProjectileKind;
  x: number;
  y: number;
  target: ProjectileTarget;
  damage: number;
  speed: number;
  hitRadius: number;
  maxLifetimeMs?: number;
  /** Optional retarget supplier used when the current target dies mid-flight. */
  retarget?: () => ProjectileTarget | null;
  /** Optional visual hook (integration_pass wires Phaser sprites here). */
  onMove?: (p: Projectile, x: number, y: number, angle: number) => void;
  onExpire?: (p: Projectile) => void;
}

function isFiniteNumber(n: unknown): n is number {
  return typeof n === 'number' && Number.isFinite(n);
}

export class Projectile {
  readonly kind: ProjectileKind;
  readonly damage: number;
  readonly speed: number;
  readonly hitRadius: number;
  readonly maxLifetimeMs: number;

  x: number;
  y: number;
  vx = 0;
  vy = 0;
  ageMs = 0;
  state: ProjectileState = 'flying';
  /** Set true by hit resolution once impact occurs. */
  hasHit = false;

  protected target: ProjectileTarget | null;
  protected retarget?: () => ProjectileTarget | null;
  protected onMove?: ProjectileOptions['onMove'];
  protected onExpire?: ProjectileOptions['onExpire'];

  constructor(opts: ProjectileOptions) {
    if (!opts || typeof opts !== 'object') throw new Error('Projectile requires options');
    if (!isFiniteNumber(opts.x) || !isFiniteNumber(opts.y)) throw new Error('Projectile requires finite origin');
    if (!isFiniteNumber(opts.damage) || opts.damage < 0) throw new Error('Projectile damage must be >= 0');
    if (!isFiniteNumber(opts.speed) || opts.speed <= 0) throw new Error('Projectile speed must be > 0');
    if (!isFiniteNumber(opts.hitRadius) || opts.hitRadius <= 0) throw new Error('Projectile hitRadius must be > 0');
    if (!opts.target) throw new Error('Projectile requires a target');

    this.kind = opts.kind;
    this.x = opts.x;
    this.y = opts.y;
    this.damage = opts.damage;
    this.speed = opts.speed;
    this.hitRadius = opts.hitRadius;
    this.maxLifetimeMs = isFiniteNumber(opts.maxLifetimeMs)
      ? Math.max(1, opts.maxLifetimeMs)
      : PROJECTILE_CONSTANTS[opts.kind].maxLifetimeMs;
    this.target = opts.target;
    this.retarget = opts.retarget;
    this.onMove = opts.onMove;
    this.onExpire = opts.onExpire;
  }

  /** Per-frame target validation: dead targets trigger retarget or expiry. */
  validateTarget(): boolean {
    if (this.state !== 'flying') return false;
    if (this.target && this.target.isAlive()) return true;
    const next = this.retarget ? this.retarget() : null;
    if (next && next.isAlive()) {
      this.target = next;
      return true;
    }
    this.target = null;
    this.expire();
    return false;
  }

  expire(): void {
    if (this.state === 'flying') {
      this.state = 'expired';
      if (this.onExpire) this.onExpire(this);
    }
  }

  markHit(): void {
    this.hasHit = true;
    this.state = 'hit';
  }

  getTarget(): ProjectileTarget | null {
    return this.target;
  }

  /** Advance one frame. Returns the resulting state. */
  update(deltaMs: number): ProjectileState {
    if (this.state !== 'flying') return this.state;
    const dt = Math.max(0, Math.min(deltaMs, 100)) / 1000;
    this.ageMs += deltaMs;
    if (this.ageMs >= this.maxLifetimeMs) {
      this.expire();
      return this.state;
    }
    if (!this.validateTarget()) return this.state;

    this.step(dt);
    if (this.onMove) {
      const angle = Math.atan2(this.vy, this.vx);
      this.onMove(this, this.x, this.y, angle);
    }
    return this.state;
  }

  /** Subclasses override for movement behaviour (homing, ballistic, etc.). */
  protected step(dt: number): void {
    const t = this.target;
    if (!t) return;
    const dx = t.x - this.x;
    const dy = t.y - this.y;
    const dist = Math.hypot(dx, dy) || 1;
    this.vx = (dx / dist) * this.speed;
    this.vy = (dy / dist) * this.speed;
    this.x += this.vx * dt;
    this.y += this.vy * dt;
  }
}

/** Arrow: fast, straight-line homing bolt. */
export class Arrow extends Projectile {
  constructor(x: number, y: number, target: ProjectileTarget, extra?: Partial<ProjectileOptions>) {
    super({
      kind: 'arrow',
      x,
      y,
      target,
      damage: PROJECTILE_CONSTANTS.arrow.damage,
      speed: PROJECTILE_CONSTANTS.arrow.speed,
      hitRadius: PROJECTILE_CONSTANTS.arrow.hitRadius,
      maxLifetimeMs: PROJECTILE_CONSTANTS.arrow.maxLifetimeMs,
      ...extra,
    });
  }
}

/** Frost bolt: slower homing bolt that applies a slow on impact. */
export class Frostbolt extends Projectile {
  readonly slowFactor: number;
  readonly slowDurationMs: number;

  constructor(x: number, y: number, target: ProjectileTarget, extra?: Partial<ProjectileOptions>) {
    super({
      kind: 'frostbolt',
      x,
      y,
      target,
      damage: PROJECTILE_CONSTANTS.frostbolt.damage,
      speed: PROJECTILE_CONSTANTS.frostbolt.speed,
      hitRadius: PROJECTILE_CONSTANTS.frostbolt.hitRadius,
      maxLifetimeMs: PROJECTILE_CONSTANTS.frostbolt.maxLifetimeMs,
      ...extra,
    });
    this.slowFactor = PROJECTILE_CONSTANTS.frostbolt.slowFactor;
    this.slowDurationMs = PROJECTILE_CONSTANTS.frostbolt.slowDurationMs;
  }

  /** Applies the slow through the enemy system's own stacking caps. */
  applySlowTo(target: ProjectileTarget): void {
    if (target.isAlive() && typeof target.applySlow === 'function') {
      target.applySlow(this.slowFactor, this.slowDurationMs);
    }
  }
}

/** Cannonball: ballistic arc; splash handled by splash.ts on impact. */
export class Cannonball extends Projectile {
  readonly splashDamage: number;
  readonly splashRadius: number;
  private gravity: number;
  private vy0: number;

  constructor(x: number, y: number, target: ProjectileTarget, extra?: Partial<ProjectileOptions>) {
    super({
      kind: 'cannonball',
      x,
      y,
      target,
      damage: PROJECTILE_CONSTANTS.cannonball.damage,
      speed: PROJECTILE_CONSTANTS.cannonball.speed,
      hitRadius: PROJECTILE_CONSTANTS.cannonball.hitRadius,
      maxLifetimeMs: PROJECTILE_CONSTANTS.cannonball.maxLifetimeMs,
      ...extra,
    });
    this.splashDamage = PROJECTILE_CONSTANTS.cannonball.splashDamage;
    this.splashRadius = PROJECTILE_CONSTANTS.cannonball.splashRadius;
    this.gravity = PROJECTILE_CONSTANTS.cannonball.gravity;
    // Launch with a slight upward arc component.
    this.vy0 = -this.gravity * 0.35;
  }

  protected step(dt: number): void {
    const t = this.target;
    if (!t) return;
    const dx = t.x - this.x;
    const dy = t.y - this.y;
    const dist = Math.hypot(dx, dy) || 1;
    this.vx = (dx / dist) * this.speed;
    // Ballistic: horizontal homing speed, vertical velocity integrates gravity.
    this.vy += this.gravity * dt;
    this.x += this.vx * dt;
    this.y += (this.vy + this.vy0) * dt;
  }
}