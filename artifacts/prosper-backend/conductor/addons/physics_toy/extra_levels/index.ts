// extra_levels: content scaler. Appends taller mixed-material tower levels
// through the glue's addLevels capability; verifies the last one is playable.
import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { buildExtraLevels } from './levels';

type MImage = Phaser.Physics.Matter.Image;

export const addon: AddonModule = {
  id: 'extra_levels',
  needs: ['addLevels', 'startLevel', 'getTotalLevels', 'getLevelIndex',
    'getEnemies', 'getBlocks', 'getShotsLeft', 'damageEnemy'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.scene;
    const o = opts || {};
    const count = Math.max(1, Math.min(7, Math.floor(Number(o.count) || 3)));
    const shotsOpt = Array.isArray(o.shots) ? o.shots as number[] : [6, 6, 7, 7, 8, 8, 9];
    const addLevels = host.cap<(l: unknown[], s?: number[]) => void>('addLevels');
    const startLevel = host.cap<(i: number) => void>('startLevel');
    const getTotalLevels = host.cap<() => number>('getTotalLevels');
    const getLevelIndex = host.cap<() => number>('getLevelIndex');
    const getEnemies = host.cap<() => MImage[]>('getEnemies');
    const getBlocks = host.cap<() => MImage[]>('getBlocks');
    const getShotsLeft = host.cap<() => number>('getShotsLeft');
    const damageEnemy = host.cap<(t: MImage, i: number) => boolean>('damageEnemy');

    const addedStart = getTotalLevels();
    const levels = buildExtraLevels(count);
    const shots = levels.map((_, i) => (typeof shotsOpt[i] === 'number' ? shotsOpt[i] : 6));
    addLevels(levels as unknown[], shots);
    const added = levels.length;

    let lastSeen = getLevelIndex();
    let destroyed = false;
    const onLevel = (idx: number): void => { lastSeen = idx; };
    host.on('level_started', onLevel);

    const wait = (ms: number): Promise<void> => new Promise((res) => {
      try { scene.time.delayedCall(ms, () => res()); } catch { res(); }
    });

    return {
      update(_time: number, _delta: number): void { /* content only */ },
      destroy(): void {
        destroyed = true;
        try { host.off('level_started', onLevel); } catch { /* ignore */ }
      },
      report(): Record<string, any> {
        return { added, addedStart, totalLevels: getTotalLevels(), lastSeenLevel: lastSeen };
      },
      async selfTest(): Promise<{ ok: boolean; detail: string }> {
        const target = addedStart + added - 1;
        if (added === 0) { return { ok: false, detail: 'no levels were added' }; }
        const orig = getLevelIndex();
        const score0 = Number(host.state.score) || 0;
        startLevel(target);
        await wait(900);
        if (destroyed) { return { ok: false, detail: 'destroyed mid-test' }; }
        const enemies = getEnemies();
        const blocks = getBlocks();
        const shotsLeft = getShotsLeft();
        if (getLevelIndex() !== target) {
          startLevel(orig);
          return { ok: false, detail: `jump failed: at ${getLevelIndex()}, want ${target}` };
        }
        if (enemies.length === 0 || blocks.length === 0 || shotsLeft <= 0) {
          startLevel(orig);
          return { ok: false, detail: `not playable: enemies=${enemies.length} blocks=${blocks.length} shots=${shotsLeft}` };
        }
        // Prove the win path: kill one target through the real impact path.
        const victim = enemies[0];
        damageEnemy(victim, 99);
        await wait(400);
        const score1 = Number(host.state.score) || 0;
        const stillThere = getEnemies().indexOf(victim) >= 0;
        startLevel(orig);
        await wait(500);
        if (stillThere || score1 <= score0) {
          return { ok: false, detail: `kill check failed: gone=${!stillThere} score ${score0}->${score1}` };
        }
        return { ok: true, detail: `level ${target + 1}: ${blocks.length} blocks, ${enemies.length} targets, kill+score verified` };
      },
    };
  },
};
