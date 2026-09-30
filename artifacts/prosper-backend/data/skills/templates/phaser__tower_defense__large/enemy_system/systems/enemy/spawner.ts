import Phaser from 'phaser';
import { Enemy, EnemyDefinition, EnemyKind, ENEMY_DEFINITIONS } from './Enemy';
import { createEnemy } from './factory';

export interface SpawnEntry {
  kind: string; // validated against ENEMY_DEFINITIONS; unknown -> skipped + warned
  count: number;
  intervalMs: number;
  delayMs?: number;
}

export interface SpawnPlan {
  entries: SpawnEntry[];
}

export interface SpawnerStats {
  spawned: number;
  skipped: number;
  remaining: number;
}

/**
 * Validates wave spawn definitions and drips enemies into the scene over time.
 * Unknown enemy types are skipped with a logged warning (never crash the wave).
 */
export class EnemySpawner {
  private scene: Phaser.Scene;
  private waypoints: Phaser.Math.Vector2[];
  private queue: { kind: EnemyKind; atMs: number; offsetIndex: number }[] = [];
  private elapsed = 0;
  private spawned = 0;
  private skipped = 0;
  private active = new Set<Enemy>();
  private onSpawn?: (enemy: Enemy) => void;

  constructor(scene: Phaser.Scene, waypoints: Phaser.Math.Vector2[]) {
    this.scene = scene;
    this.waypoints = waypoints;
  }

  get stats(): SpawnerStats {
    return { spawned: this.spawned, skipped: this.skipped, remaining: this.queue.length };
  }

  get activeEnemies(): Enemy[] { return [...this.active]; }
  get isFinished(): boolean { return this.queue.length === 0; }

  setSpawnCallback(cb: (enemy: Enemy) => void): void { this.onSpawn = cb; }

  /** Queue a wave plan. Invalid entries are skipped with warnings. */
  scheduleWave(plan: SpawnPlan): void {
    this.elapsed = 0;
    this.queue = [];
    if (!plan || !Array.isArray(plan.entries)) {
      console.warn('[EnemySpawner] Invalid wave plan: missing entries array. Nothing scheduled.');
      return;
    }
    let cursorMs = 0;
    let offsetIndex = 0;
    for (const entry of plan.entries) {
      if (!entry || typeof entry.kind !== 'string') {
        console.warn('[EnemySpawner] Skipping malformed spawn entry:', entry);
        this.skipped++;
        continue;
      }
      const def = ENEMY_DEFINITIONS[entry.kind as EnemyKind];
      if (!def) {
        console.warn(`[EnemySpawner] Unknown enemy type "${entry.kind}" — skipping ${entry.count ?? 0} spawns.`);
        this.skipped++;
        continue;
      }
      const count = Math.max(0, Math.floor(entry.count ?? 0));
      const interval = Math.max(50, entry.intervalMs ?? 800);
      cursorMs += Math.max(0, entry.delayMs ?? 0);
      for (let i = 0; i < count; i++) {
        this.queue.push({ kind: def.kind, atMs: cursorMs, offsetIndex });
        cursorMs += interval;
        offsetIndex++;
      }
    }
    this.queue.sort((a, b) => a.atMs - b.atMs);
  }

  /** Frame tick: spawn due enemies and update active ones. */
  update(deltaMs: number): void {
    this.elapsed += deltaMs;
    while (this.queue.length > 0 && this.queue[0].atMs <= this.elapsed) {
      const next = this.queue.shift()!;
      this.spawn(next.kind, next.offsetIndex);
    }
    for (const enemy of [...this.active]) {
      const state = enemy.update(deltaMs);
      if (state !== 'moving') this.active.delete(enemy);
    }
  }

  private spawn(kind: EnemyKind, offsetIndex: number): void {
    // Enemies queued on the same tick stack with a small path offset so
    // sprites don't perfectly overlap at the spawn point.
    const offsetPx = (offsetIndex % 4) * 12;
    const enemy = createEnemy(this.scene, this.waypoints, kind, {}, offsetPx);
    if (!enemy) return;
    this.active.add(enemy);
    this.spawned++;
    this.onSpawn?.(enemy);
  }

  /** Remove an enemy from the active set (e.g. killed by a tower). */
  remove(enemy: Enemy): void { this.active.delete(enemy); }

  clear(): void {
    for (const e of this.active) { try { e.sprite.destroy(); } catch { /* already gone */ } }
    this.active.clear();
    this.queue = [];
  }
}