/**
 * Bastion Pass — tower system base module.
 * This file is the canonical implementation; it is valid plain JS and valid TS,
 * and base_tower.ts mirrors it byte-for-byte so both build outputs agree.
 */

export class Vec2 {
  constructor(x = 0, y = 0) {
    this.x = x;
    this.y = y;
  }
  distanceTo(other) {
    const dx = this.x - other.x;
    const dy = this.y - other.y;
    return Math.sqrt(dx * dx + dy * dy);
  }
}

export class Enemy {
  constructor(x, y, speed, health) {
    this.position = new Vec2(x, y);
    this.speed = speed;
    this.health = health;
    this.slowFactor = 1;
    this.slowTimer = 0;
    this.alive = true;
  }
  applyDamage(amount) {
    this.health -= amount;
    if (this.health <= 0) this.alive = false;
    return !this.alive;
  }
  applySlow(factor, duration) {
    this.slowFactor = Math.min(this.slowFactor, factor);
    this.slowTimer = Math.max(this.slowTimer, duration);
  }
  update(dt) {
    if (this.slowTimer > 0) {
      this.slowTimer -= dt;
      if (this.slowTimer <= 0) this.slowFactor = 1;
    }
    this.position.y += this.speed * this.slowFactor * dt;
  }
}

export class Projectile {
  constructor(x, y, target, damage, speed, splashRadius = 0, slowFactor = 0, slowDuration = 0) {
    this.position = new Vec2(x, y);
    this.target = target;
    this.damage = damage;
    this.speed = speed;
    this.splashRadius = splashRadius;
    this.slowFactor = slowFactor;
    this.slowDuration = slowDuration;
    this.landed = false;
  }
  update(dt, enemies) {
    if (!this.target || !this.target.alive) {
      this.landed = true;
      return;
    }
    const dir = {
      x: this.target.position.x - this.position.x,
      y: this.target.position.y - this.position.y,
    };
    const len = Math.sqrt(dir.x * dir.x + dir.y * dir.y) || 1;
    const step = this.speed * dt;
    if (step >= len) {
      this.position.x = this.target.position.x;
      this.position.y = this.target.position.y;
      this.impact(enemies);
      this.landed = true;
      return;
    }
    this.position.x += (dir.x / len) * step;
    this.position.y += (dir.y / len) * step;
  }
  impact(enemies) {
    for (const e of enemies) {
      if (!e.alive) continue;
      const d = this.position.distanceTo(e.position);
      if (this.splashRadius > 0 && d <= this.splashRadius) {
        e.applyDamage(this.damage);
        if (this.slowFactor > 0) e.applySlow(this.slowFactor, this.slowDuration);
      } else if (d <= 0.001) {
        e.applyDamage(this.damage);
        if (this.slowFactor > 0) e.applySlow(this.slowFactor, this.slowDuration);
      }
    }
  }
}

export class Tower {
  constructor(x, y, config) {
    this.position = new Vec2(x, y);
    this.range = config.range;
    this.damage = config.damage;
    this.fireCooldown = config.fireCooldown;
    this.projectileSpeed = config.projectileSpeed || 10;
    this.splashRadius = config.splashRadius || 0;
    this.slowFactor = config.slowFactor || 0;
    this.slowDuration = config.slowDuration || 0;
    this.cooldown = 0;
    this.totalDamageDealt = 0;
    this.shotsFired = 0;
  }
  acquireTarget(enemies) {
    let best = null;
    let bestDist = Infinity;
    for (const e of enemies) {
      if (!e.alive) continue;
      const d = this.position.distanceTo(e.position);
      if (d <= this.range && d < bestDist) {
        best = e;
        bestDist = d;
      }
    }
    return best;
  }
  fire(target) {
    this.shotsFired++;
    return new Projectile(
      this.position.x,
      this.position.y,
      target,
      this.damage,
      this.projectileSpeed,
      this.splashRadius,
      this.slowFactor,
      this.slowDuration
    );
  }
  update(dt, enemies, projectiles) {
    this.cooldown -= dt;
    if (this.cooldown <= 0) {
      const target = this.acquireTarget(enemies);
      if (target) {
        projectiles.push(this.fire(target));
        this.cooldown = this.fireCooldown;
      }
    }
  }
}

export function createTower(type, x, y) {
  const configs = {
    cannon: { range: 3, damage: 40, fireCooldown: 1.5, projectileSpeed: 6, splashRadius: 1.2 },
    frost: { range: 2.5, damage: 8, fireCooldown: 1.0, projectileSpeed: 8, slowFactor: 0.5, slowDuration: 2 },
    archer: { range: 4, damage: 15, fireCooldown: 0.5, projectileSpeed: 14 },
  };
  const cfg = configs[type];
  if (!cfg) throw new Error('Unknown tower type: ' + type);
  return new Tower(x, y, cfg);
}