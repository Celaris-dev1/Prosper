import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export const addon: AddonModule = {
  id: 'extra_waves',
  needs: ['scene', 'width', 'height', 'enemies', 'combat', 'addScore', 'player', 'startWave', 'enemySpawnBox', 'setEnemyDifficulty', 'state', 'playerState', 'startWaveAt'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.cap('scene') as Phaser.Scene;
    const width = host.cap('width') as number;
    const height = host.cap('height') as number;
    const enemies = host.cap('enemies') as any;
    const combat = host.cap('combat') as any;
    const addScore = host.cap('addScore') as (n: number) => void;
    const player = host.cap('player') as Phaser.Physics.Arcade.Image;
    const startWave = host.cap('startWave') as () => void;
    const enemySpawnBox = host.cap('enemySpawnBox') as { x: number; y: number; w: number; h: number };
    const setEnemyDifficulty = host.cap('setEnemyDifficulty') as (n: number) => void;
    const state = host.cap('state') as Record<string, any>;

    const extraWaves = opts.extraWaves ?? 0;
    const bossWaveInterval = opts.bossWaveInterval ?? 4;

    let waveClearedCount = 0;
    let sectorCleared = false;
    let totalWaves = 5;
    let installed = false;

    const onWaveStart = (wave: number, total: number) => { totalWaves = total; };
    const onWaveClear = (wave: number) => {
      if (sectorCleared) return;
      waveClearedCount++;
      if (wave >= totalWaves && waveClearedCount >= extraWaves) { sectorCleared = true; return; }
      if (wave >= totalWaves && wave < totalWaves + extraWaves) {
        const extraWave = wave - totalWaves + 1;
        const diff = 1.3 + extraWave * 0.15;
        setEnemyDifficulty(diff);
        const rows = Math.min(3 + extraWave, 5);
        const cols = Math.min(6 + extraWave, 10);
        const spawnX = width / 2;
        const spawnY = enemySpawnBox.y + 30;
        enemies.spawnWave(rows, cols, spawnX, spawnY, 80, 55);
        addScore(500 * wave);
        const kinds = ['fighter', 'scout', 'heavy', 'fighter', 'ufo'];
        for (let i = 0; i < rows * cols; i++) {
          const kind = kinds[(i + extraWave) % kinds.length];
          if (kind === 'ufo' && i % 2 === 0) {
            enemies.spawn({ x: spawnX + Phaser.Math.Between(-200, 200), y: spawnY - 20, kind: 'ufo', health: 20 + extraWave * 5 });
          }
        }
      }
    };
    const onSectorClear = () => { sectorCleared = true; };
    const onGameOver = () => { sectorCleared = true; };

    host.on('wave:start', onWaveStart);
    host.on('wave:clear', onWaveClear);
    host.on('sector:clear', onSectorClear);
    host.on('game:over', onGameOver);

    installed = true;

    return {
      update(_time: number, _delta: number): void {},
      destroy(): void {
        host.off('wave:start', onWaveStart);
        host.off('wave:clear', onWaveClear);
        host.off('sector:clear', onSectorClear);
        host.off('game:over', onGameOver);
        installed = false;
      },
      report(): Record<string, any> {
        return { installed, extraWaves, waveClearedCount, sectorCleared };
      },
      async selfTest(): Promise<{ ok: boolean; detail: string }> {
        if (!installed) return { ok: false, detail: 'addon not installed' };
        const startWaveAt = host.cap('startWaveAt') as (n: number) => void;
        const getState = host.cap('playerState') as () => any;
        if (!startWaveAt || !getState) return { ok: false, detail: 'missing startWaveAt or playerState' };
        const targetWave = totalWaves + extraWaves;
        startWaveAt(targetWave);
        for (let i = 0; i < 60; i++) {
          await new Promise(r => setTimeout(r, 100));
          const st = getState();
          if (st.wave >= targetWave && st.waveTotal >= targetWave) {
            const liveEnemies = (enemies as any).getEnemies?.() ?? [];
            const active = liveEnemies.filter((e: any) => e.active).length;
            return { ok: true, detail: `jumped to wave ${st.wave}/${st.waveTotal}, ${active} enemies active` };
          }
        }
        return { ok: false, detail: 'timeout waiting for wave jump' };
      }
    };
  }
};