// Live self-test for special_shots: fires each special through the real
// projectile + real collisions and verifies the effect on real game state.
import Phaser from 'phaser';
import type { AddonHost } from '../host';
import type { ShotType, MImage } from './shots';

export interface ShotsCtx {
  scene: Phaser.Scene;
  host: AddonHost;
  selectType(t: ShotType): void;
  arm(p: MImage | null): void;
  getProjectile(): MImage | null;
  launchProjectile(vx: number, vy: number): void;
  resetProjectile(): void;
  getEnemies(): MImage[];
  getBlocks(): MImage[];
  damageEnemy(t: MImage, i: number): boolean;
  damageBlock(t: MImage, i: number): boolean;
  counts(): { detonations: number; shardsSpawned: number; splitAttempts: number };
  isDestroyed(): boolean;
  forceSplit(): void;
}

function wait(scene: Phaser.Scene, ms: number): Promise<void> {
  return new Promise((res) => {
    try {
      setTimeout(() => { try { res(); } catch { res(); } }, ms);
    } catch { res(); }
  });
}

/** Shove the live projectile from (x, y) with velocity (vx, vy) so it really collides. */
function ram(p: MImage | null, x: number, y: number, vx: number, vy: number): boolean | { error: string } {
  try {
    if (!p) { return false; }
    let active: boolean;
    try { active = p.active; } catch { return false; }
    if (!active) { return false; }
    let body: any;
    try { body = p.body; } catch { return false; }
    if (!body) { return false; }
    let pos: any;
    try { pos = body.position; } catch { return false; }
    if (!pos || typeof pos.x !== 'number' || typeof pos.y !== 'number') { return false; }
    try { body.isSleeping = false; } catch { }
    try { p.setPosition(x, y); } catch (e) { return { error: 'setPosition: ' + String(e?.message || e) }; }
    try { p.setVelocity(vx, vy); } catch (e) { return { error: 'setVelocity: ' + String(e?.message || e) }; }
    try { body.isSleeping = false; } catch { }
    return true;
  } catch (e) {
    return { error: 'outer: ' + String(e?.message || e) };
  }
}

function aim(c: ShotsCtx, tx: number, ty: number, speed: number): boolean {
  try {
    const p = c.getProjectile();
    if (!p || !p.active || !p.body) { return false; }
    let b: any;
    try { b = p.body; } catch { return false; }
    if (!b) { return false; }
    let pos: any;
    try { pos = b.position; } catch { return false; }
    if (!pos || typeof pos.x !== 'number' || typeof pos.y !== 'number') { return false; }
    const dx = tx - p.x;
    const dy = ty - p.y;
    const d = Math.hypot(dx, dy) || 1;
    c.launchProjectile((dx / d) * speed, (dy / d) * speed);
    return true;
  } catch { return false; }
}

export function runSelfTest(c: ShotsCtx): Promise<{ ok: boolean; detail: string }> {
  return (async () => {
    try {
      const score = (): number => Number(c.host.state.score) || 0;
      const liveBlocks = (): MImage[] => c.getBlocks().filter((b) => b && b.active);
      const liveFoes = (): MImage[] => c.getEnemies().filter((e) => e && e.active);
      const notes: string[] = [];

      // --- BOMB: detonate on real impact, real blast damage + score. ---
      try { c.resetProjectile(); } catch (e) { return { ok: false, detail: 'bomb: resetProjectile threw ' + String(e?.message || e) }; }
      await wait(c.scene, 250).catch(() => {});
      try { c.selectType('bomb'); } catch (e) { return { ok: false, detail: 'bomb: selectType threw ' + String(e?.message || e) }; }
      const foes0 = liveFoes();
      const blocks0 = liveBlocks();
      if (foes0.length === 0 || blocks0.length === 0) {
        return { ok: false, detail: 'no targets to test against' };
      }
      const s0 = score();
      const d0 = c.counts().detonations;
      const n0 = liveBlocks().length;
      const tgt = blocks0[0];
      if (!aim(c, tgt.x, tgt.y, 20)) { return { ok: false, detail: 'bomb: launch failed' }; }
      const launchedBomb = c.getProjectile();
      try { c.arm(launchedBomb); } catch (e) { return { ok: false, detail: 'bomb: arm threw ' + String(e?.message || e) }; }
      await wait(c.scene, 350).catch(() => {});
      const ramResult = ram(launchedBomb, tgt.x - 38, tgt.y, 10, 1);
      if (ramResult === false) { return { ok: false, detail: 'bomb: ram failed - projectile invalid' }; }
      if (typeof ramResult === 'object' && 'error' in ramResult) { return { ok: false, detail: 'bomb: ram threw ' + ramResult.error }; }
      await wait(c.scene, 1400).catch(() => {});
      if (c.isDestroyed()) { return { ok: false, detail: 'destroyed mid-test' }; }
      const bombBoom = c.counts().detonations > d0;
      const bombHurt = score() > s0 || liveBlocks().length < n0;
      if (!bombBoom || !bombHurt) {
        return { ok: false, detail: `bomb: booms=${c.counts().detonations - d0} blocks ${n0}->${liveBlocks().length} score ${s0}->${score()}` };
      }
      notes.push(`bomb detonated, blocks ${n0}->${liveBlocks().length}, score ${s0}->${score()}`);

// --- SPLITTER: real launch spawns live shards. ---
      try { c.resetProjectile(); } catch (e) { return { ok: false, detail: 'splitter: resetProjectile threw ' + String(e?.message || e) }; }
      await wait(c.scene, 250).catch(() => {});
      try { c.selectType('splitter'); } catch (e) { return { ok: false, detail: 'splitter: selectType threw ' + String(e?.message || e) }; }
      const sh0 = c.counts().shardsSpawned;
      // Aim upward into empty space so the projectile flies freely before splitting
      const p0 = c.getProjectile();
      if (!p0 || !p0.active) { return { ok: false, detail: 'splitter: no projectile' }; }
      if (!aim(c, p0.x, p0.y - 300, 20)) { return { ok: false, detail: 'splitter: launch failed' }; }
      const launchedSplitter = c.getProjectile();
      try { c.arm(launchedSplitter); } catch (e) { return { ok: false, detail: 'splitter: arm threw ' + String(e?.message || e) }; }
      const processed = c.forceSplit();
      await wait(c.scene, 200).catch(() => {});
      if (c.counts().shardsSpawned <= sh0) {
        return { ok: false, detail: `splitter: no shards spawned (processed=${processed} attempts=${c.counts().splitAttempts} midShards=${c.counts().shardsSpawned - sh0})` };
      }
      notes.push(`splitter spawned ${c.counts().shardsSpawned - sh0} shards`);

      // --- HEAVY: density really applied, smashes a real block. ---
      try { c.resetProjectile(); } catch (e) { return { ok: false, detail: 'heavy: resetProjectile threw ' + String(e?.message || e) }; }
      await wait(c.scene, 250).catch(() => {});
      try { c.selectType('heavy'); } catch (e) { return { ok: false, detail: 'heavy: selectType threw ' + String(e?.message || e) }; }
      const hb = liveBlocks()[0];
      if (!hb) { return { ok: false, detail: 'heavy: no blocks left' }; }
      // Arm the resting projectile first (heavy mods apply before launch)
      const restingHeavy = c.getProjectile();
      try { c.arm(restingHeavy); } catch (e) { return { ok: false, detail: 'heavy: arm threw ' + String(e?.message || e) }; }
      await wait(c.scene, 100).catch(() => {});
      // Verify heavy mods applied
      const dens = restingHeavy && restingHeavy.active && restingHeavy.body ? Number(((restingHeavy as unknown as { body?: any }).body || {}).density) || 0 : 0;
      const grew = restingHeavy && restingHeavy.active ? restingHeavy.scaleX > 0.8 : false;
      if (!(dens > 0.005 && grew)) {
        return { ok: false, detail: `heavy: modifier missing (density=${dens} scale=${restingHeavy ? restingHeavy.scaleX : '?'})` };
      }
      // Now launch
      if (!aim(c, hb.x, hb.y, 20)) { return { ok: false, detail: 'heavy: launch failed' }; }
      const launchedHeavy = c.getProjectile();
      await wait(c.scene, 250).catch(() => {});
      const st0 = hb.active ? Number((hb.getData('blockState') || {}).damage) || 0 : -1;
      const s1 = score();
      const heavyRamResult = ram(launchedHeavy, hb.x - 42, hb.y, 12, 1);
      if (heavyRamResult === false) { return { ok: false, detail: 'heavy: ram failed - projectile invalid' }; }
      if (typeof heavyRamResult === 'object' && 'error' in heavyRamResult) { return { ok: false, detail: 'heavy: ram threw ' + heavyRamResult.error }; }
      await wait(c.scene, 1300).catch(() => {});
      const st1 = hb.active ? Number((hb.getData('blockState') || {}).damage) || 0 : -1;
      const smashed = !hb.active || st1 > st0 || score() > s1;
      if (!smashed) {
        return { ok: false, detail: `heavy: no damage (dmg ${st0}->${st1}, score ${s1}->${score()})` };
      }
      notes.push(`heavy density=${dens.toFixed(4)}, block dmg ${st0}->${hb.active ? st1 : 'destroyed'}`);

      try { c.resetProjectile(); } catch (e) { return { ok: false, detail: 'cleanup: resetProjectile threw ' + String(e?.message || e) }; }
      try { c.selectType('normal'); } catch (e) { return { ok: false, detail: 'cleanup: selectType threw ' + String(e?.message || e) }; }
      return { ok: true, detail: notes.join('; ') };
    } catch (e) {
      return { ok: false, detail: 'self-test threw: ' + String(e && e.message || e) };
    }
  })().catch(e => ({ ok: false, detail: 'self-test threw: ' + String(e && e.message || e) }));
}
