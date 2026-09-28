// Live self-test for tnt_bonus: stages a crate beside a real tower block,
// rams it with the real launched projectile and checks blast + score.
import Phaser from 'phaser';
import type { AddonHost } from '../host';

export type MImage = Phaser.Physics.Matter.Image;

export interface TntCtx {
  scene: Phaser.Scene;
  host: AddonHost;
  spawnCrateAt(x: number, y: number): boolean;
  getProjectile(): MImage | null;
  launchProjectile(vx: number, vy: number): void;
  resetProjectile(): void;
  startLevel(i: number): void;
  getLevelIndex(): number;
  getEnemies(): MImage[];
  getBlocks(): MImage[];
  damageEnemy(t: MImage, i: number): boolean;
  damageBlock(t: MImage, i: number): boolean;
  blastRadius: number;
  counts(): { spawned: number; detonated: number; testDetonated?: number };
  isDestroyed(): boolean;
}

function wait(scene: Phaser.Scene, ms: number): Promise<void> {
  return new Promise((res) => {
    try { scene.time.delayedCall(ms, () => res()); } catch { res(); }
  });
}

export async function runSelfTest(c: TntCtx): Promise<{ ok: boolean; detail: string }> {
  const score = (): number => Number(c.host.state.score) || 0;
  const liveBlocks = (): MImage[] => c.getBlocks().filter((b) => b && b.active);
  const orig = c.getLevelIndex();
  if (liveBlocks().length === 0) {
    c.startLevel(0);
    await wait(c.scene, 1500);
  }
  if (c.getEnemies().filter((e) => e && e.active).length === 0) {
    // Fresh tower so the blast can prove itself on living targets.
    c.startLevel(c.getLevelIndex());
  }
  // Let the (possibly fresh) tower settle so staging coordinates hold.
  await wait(c.scene, 1800);
  if (c.isDestroyed()) { return { ok: false, detail: 'destroyed mid-test' }; }
  const blocks = liveBlocks();
  if (blocks.length === 0) {
    return { ok: false, detail: 'no blocks to test against' };
  }
  const anchor0 = blocks[0];
  const s0 = score();
  const n0 = liveBlocks().length;
  // Find a drop column: open sky above a clear ground spot, well within
  // blast range of the tower (margin absorbs settle drift), so the rammed
  // shot falls cleanly onto the crate.
  const columnClear = (x: number): boolean => {
    for (const b of liveBlocks()) {
      if (Math.abs(b.x - x) < 56 && b.y > 340 && b.y < 500) { return false; }
    }
    return true;
  };
  const nearestBlock = (x: number, y: number): number => {
    let m = 1e9;
    for (const b of liveBlocks()) { m = Math.min(m, Math.hypot(b.x - x, b.y - y)); }
    return m;
  };
  const findColumn = (): number => {
    const ax = liveBlocks()[0] ? liveBlocks()[0].x : anchor0.x;
    for (let step = 90; step <= 230; step += 10) {
      for (const dx of [-step, step]) {
        const x = Math.max(60, Math.min(900, ax + dx));
        if (columnClear(x) && nearestBlock(x, 486) <= c.blastRadius - 30) { return x; }
      }
    }
    return 0;
  };
  c.resetProjectile();
  await wait(c.scene, 250);
  const p0 = c.getProjectile();
  if (!p0) { return { ok: false, detail: 'no projectile' }; }
  // Mark it launched (stays near the sling), then drop it onto the crate:
  // teleport + modest velocity (no tunneling at low headless framerates),
  // so the impact itself is a real collision.
  c.launchProjectile(0, -5);
  await wait(c.scene, 200);
  let diag = 'n/a';
  let crateX = 0;
  const ramOnce = (): void => {
    try {
      const col = findColumn();
      if (col) {
        crateX = col;
        c.spawnCrateAt(crateX, 486);
      }
      if (!crateX) { diag = 'no column'; return; }
      const p = c.getProjectile();
      if (p && p.active && p.body) {
        const b = p.body as any;
        b.isSleeping = false;
        p.setPosition(crateX, 486 - 34);
        p.setVelocity(0, 10);
        b.isSleeping = false;
        diag = `proj@${Math.round(p.x)},${Math.round(p.y)} launched=${p.getData('launched')} crate@${Math.round(crateX)},486`;
      } else {
        diag = 'proj missing/inactive';
      }
    } catch (e) { diag = 'ram threw ' + String(e).slice(0, 80); }
  };
  ramOnce();
  await wait(c.scene, 1600);
  if ((Number(c.counts().testDetonated) || 0) < 1) {
    ramOnce(); // fresh column + fresh crate: deterministic recovery.
    await wait(c.scene, 1200);
  }
  if (c.isDestroyed()) { return { ok: false, detail: 'destroyed mid-test' }; }
  const testBooms = Number(c.counts().testDetonated) || 0;
  const broke = liveBlocks().length < n0;
  const paid = score() > s0;
  c.resetProjectile();
  if (orig !== c.getLevelIndex()) { c.startLevel(orig); }
  if (testBooms < 1 || (!broke && !paid)) {
    return { ok: false, detail: `test crate missed: testBooms=${testBooms} blocks ${n0}->${liveBlocks().length} score ${s0}->${score()} ram[${diag}]` };
  }
  return { ok: true, detail: `test crate detonated, blocks ${n0}->${liveBlocks().length}, score ${s0}->${score()}` };
}
