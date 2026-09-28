// Live self-test for boss: jumps to the fortress, strikes the king to zero
// through damageEnemy (the real impact path) and checks the defeat + score.
import Phaser from 'phaser';
import type { AddonHost } from '../host';

export type MImage = Phaser.Physics.Matter.Image;
export type BossState = 'idle' | 'active' | 'defeated';

export interface BossCtx {
  scene: Phaser.Scene;
  host: AddonHost;
  startLevel(i: number): void;
  getLevelIndex(): number;
  getEnemies(): MImage[];
  damageEnemy(t: MImage, i: number): boolean;
  bossIndex: number;
  maxHp: number;
  bonus: number;
  findBoss(): MImage | null;
  isDestroyed(): boolean;
  getState(): BossState;
  wasDefeated(): boolean;
}

function wait(scene: Phaser.Scene, ms: number): Promise<void> {
  return new Promise((res) => {
    try { scene.time.delayedCall(ms, () => res()); } catch { res(); }
  });
}

export async function runSelfTest(c: BossCtx): Promise<{ ok: boolean; detail: string }> {
  const score = (): number => Number(c.host.state.score) || 0;
  const orig = c.getLevelIndex();
  c.startLevel(c.bossIndex);
  await wait(c.scene, 1700);
  if (c.isDestroyed()) { return { ok: false, detail: 'destroyed mid-test' }; }
  if (c.getLevelIndex() !== c.bossIndex) {
    return { ok: false, detail: `jump failed: at ${c.getLevelIndex()}, want ${c.bossIndex}` };
  }
  let king = c.findBoss();
  if (!king || c.getState() !== 'active') {
    c.startLevel(orig);
    return { ok: false, detail: 'boss was not enthroned (no possession)' };
  }
  const s0 = score();
  // Strike through the same path the player's shots use, until he falls.
  for (let hit = 0; hit < c.maxHp + 2; hit++) {
    king = c.findBoss();
    if (!king) { break; }
    c.damageEnemy(king, 99);
    await wait(c.scene, 600);
    if (c.wasDefeated()) { break; }
  }
  const gone = c.findBoss() === null;
  const s1 = score();
  const won = c.wasDefeated() && gone && s1 > s0;
  c.startLevel(orig);
  await wait(c.scene, 500);
  if (!won) {
    return { ok: false, detail: `defeat check failed: defeated=${c.wasDefeated()} gone=${gone} score ${s0}->${s1}` };
  }
  return { ok: true, detail: `king took ${c.maxHp} hits, defeated, score ${s0}->${s1} (+${c.bonus} bonus)` };
}
