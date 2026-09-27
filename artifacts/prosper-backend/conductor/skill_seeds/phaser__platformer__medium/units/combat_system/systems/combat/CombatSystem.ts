import { DEFAULT_COMBAT_TUNING } from './combatConfig.js';
import type { CombatTuning } from './combatConfig.js';
import type { EnemyLike } from './EnemyBehaviors.js';
import { isLiveEnemy } from './EnemyBehaviors.js';

export interface CombatBodyLike {
  enable?: boolean;
  top: number;
  bottom: number;
  velocity: { x: number; y: number };
  setVelocity?: (x: number, y: number) => unknown;
}

export interface CombatActorLike {
  active?: boolean;
  x: number;
  body?: CombatBodyLike | null;
  setTint?: (color: number) => unknown;
  clearTint?: () => unknown;
}

export interface CombatHooks {
  onStomp?: (enemy: EnemyLike) => void;
  onPlayerHurt?: (damage: number, source: unknown) => void;
  onEnemyDefeated?: (enemy: EnemyLike) => void;
}

export interface CombatSceneLike {
  time?: { delayedCall?: (delay: number, callback: () => void) => unknown };
  tweens?: { add?: (config: Record<string, unknown>) => unknown };
  physics?: { world?: { bounds?: { left: number; right: number; top: number; bottom: number } } };
}

export interface DamageSource {
  damage?: number;
  active?: boolean;
  body?: { enable?: boolean } | null;
}

export class CombatSystem {
  private invulnerableUntil = 0;
  private readonly defeated = new WeakSet<object>();
  private readonly processedPairs = new WeakMap<object, WeakSet<object>>();
  private lastContactFrame = -1;
  private readonly tuning: CombatTuning;

  constructor(
    private readonly scene: CombatSceneLike,
    private readonly player: CombatActorLike,
    private readonly hooks: CombatHooks = {},
    tuning: Partial<CombatTuning> = {},
  ) {
    this.tuning = resolveTuning(tuning);
  }

  resolveEnemyContact(enemy: EnemyLike, now: number): 'stomp' | 'hurt' | 'ignored' {
    if (!isLiveEnemy(enemy) || !validActor(this.player) || !Number.isFinite(now)) return 'ignored';
    if (this.defeated.has(enemy as object)) return 'ignored';
    if (this.wasProcessed(this.player as object, enemy as object, now)) return 'ignored';

    const playerBody = this.player.body!;
    const enemyBody = enemy.body as EnemyLike['body'] & { top?: number };
    const enemyTop = typeof enemyBody.top === 'number' ? enemyBody.top : enemy.y;
    const stomp = playerBody.velocity.y > 0 &&
      playerBody.bottom <= enemyTop + this.tuning.stompTopTolerance;

    if (stomp) {
      this.defeated.add(enemy as object);
      if (enemy.body) enemy.body.enable = false;
      enemy.active = false;
      playerBody.setVelocity?.(playerBody.velocity.x, -this.tuning.stompBounceVelocity);
      this.hooks.onStomp?.(enemy);
      this.hooks.onEnemyDefeated?.(enemy);
      return 'stomp';
    }

    const damage = 1;
    if (!this.applyDamage(damage, enemy, now)) return 'ignored';
    return 'hurt';
  }

  applyDamage(damage: number, source: unknown, now: number): boolean {
    if (!Number.isFinite(damage) || damage <= 0 || !validActor(this.player) || !Number.isFinite(now)) return false;
    if (now < this.invulnerableUntil) return false;
    if (source && typeof source === 'object') {
      const hazard = source as DamageSource;
      if (hazard.active === false || hazard.body?.enable === false) return false;
    }

    this.invulnerableUntil = now + this.tuning.invulnerabilityMs;
    const direction = sourceX(source) < this.player.x ? 1 : -1;
    this.player.body!.setVelocity?.(direction * this.tuning.knockbackX, -this.tuning.knockbackY);
    this.player.setTint?.(0xff7777);
    this.scene.time?.delayedCall?.(this.tuning.invulnerabilityMs, () => this.player.clearTint?.());
    this.hooks.onPlayerHurt?.(damage, source);
    return true;
  }

  update(now: number): void {
    if (!validActor(this.player)) return;
    const bounds = this.scene.physics?.world?.bounds;
    if (!bounds) return;
    for (const candidate of this.currentEnemies) {
      const enemy = candidate;
      if (!enemy.active) continue;
      if (enemy.x < bounds.left - this.tuning.cleanupMargin ||
          enemy.x > bounds.right + this.tuning.cleanupMargin ||
          enemy.y < bounds.top - this.tuning.cleanupMargin ||
          enemy.y > bounds.bottom + this.tuning.cleanupMargin) {
        enemy.active = false;
        if (enemy.body) enemy.body.enable = false;
      }
    }
  }

  private readonly currentEnemies = new Set<EnemyLike>();

  trackEnemy(enemy: EnemyLike): boolean {
    if (!isLiveEnemy(enemy)) return false;
    this.currentEnemies.add(enemy);
    return true;
  }

  private wasProcessed(player: object, enemy: object, now: number): boolean {
    const frame = Math.floor(now);
    if (frame !== this.lastContactFrame) {
      this.lastContactFrame = frame;
      this.processedPairs = new WeakMap<object, WeakSet<object>>();
    }
    let pairs = this.processedPairs.get(player);
    if (!pairs) {
      pairs = new WeakSet<object>();
      this.processedPairs.set(player, pairs);
    }
    if (pairs.has(enemy)) return true;
    pairs.add(enemy);
    return false;
  }
}

function validActor(actor: CombatActorLike): boolean {
  return Boolean(actor && actor.active !== false && Number.isFinite(actor.x) &&
    actor.body && actor.body.enable !== false && actor.body.velocity &&
    Number.isFinite(actor.body.velocity.x) && Number.isFinite(actor.body.velocity.y) &&
    Number.isFinite(actor.body.top) && Number.isFinite(actor.body.bottom));
}

function sourceX(source: unknown): number {
  if (source && typeof source === 'object' && Number.isFinite((source as { x?: number }).x)) {
    return (source as { x: number }).x;
  }
  return 0;
}

function resolveTuning(input: Partial<CombatTuning>): CombatTuning {
  const tuning = { ...DEFAULT_COMBAT_TUNING, ...input };
  for (const value of Object.values(tuning)) {
    if (!Number.isFinite(value) || value < 0) throw new RangeError('Combat tuning must be finite and non-negative');
  }
  return tuning;
}