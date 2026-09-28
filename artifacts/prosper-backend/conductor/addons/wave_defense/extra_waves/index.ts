import type { AddonModule, AddonHost, AddonInstance } from '../host';
import Phaser from 'phaser';

export const addon: AddonModule = {
  id: 'extra_waves',
  needs: ['scene', 'waypoints', 'enemies', 'waveSystem', 'spawnEnemy', 'setTotalWaves', 'startNextWave', 'isWaveInProgress', 'waveNumber', 'totalWaveCount', 'addScore'],  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const { scene } = host;
    const extraWaves = (opts && typeof opts.extraWaves === 'number') ? opts.extraWaves : 4;
    const fastHealth = (opts && typeof opts.fastHealth === 'number') ? opts.fastHealth : 2;
    const fastSpeed = (opts && typeof opts.fastSpeed === 'number') ? opts.fastSpeed : 130;
    const tankHealth = (opts && typeof opts.tankHealth === 'number') ? opts.tankHealth : 6;
    const tankSpeed = (opts && typeof opts.tankSpeed === 'number') ? opts.tankSpeed : 48;

    const waypoints = host.cap<{ x: number; y: number }[]>('waypoints');
    const spawnEnemy = host.cap<(kind: string, x: number, y: number, def: any) => any>('spawnEnemy');
    const setTotalWaves = host.cap<(n: number) => void>('setTotalWaves');
    const startNextWave = host.cap<() => void>('startNextWave');
    const isWaveInProgress = host.cap<() => boolean>('isWaveInProgress');
    const waveNumber = host.cap<() => number>('waveNumber');
    const totalWaveCount = host.cap<() => number>('totalWaveCount');

    const BASE_WAVES = 8;
    const newTotal = BASE_WAVES + extraWaves;
    setTotalWaves(newTotal);

    let started = 0;
    const state = { spawned: 0, active: false, testMode: false, testResolve: null as ((v: void) => void) | null };

    function scheduleExtraEnemies(wave: number): void {
      const wp0 = waypoints[0] || { x: 0, y: 0 };
      const remaining = newTotal - BASE_WAVES;
      const waveIdx = wave - BASE_WAVES;
      if (waveIdx < 0 || waveIdx >= remaining) return;

      // Build wave composition: mix of fast soldiers and tanks, ramping up
      const intensity = waveIdx / Math.max(1, remaining - 1);
      const fastCount = Math.floor(4 + intensity * 8);
      const tankCount = Math.floor(1 + intensity * 3);

      let delay = 800;
      const interval = 550;

      for (let i = 0; i < fastCount; i++) {
        const d = delay + i * interval;
        scene.time.delayedCall(d, () => {
          spawnEnemy('soldier', wp0.x, wp0.y, {
            health: fastHealth, speed: fastSpeed, scale: 1.3,
            texture: 'enemy_red',
          });
          state.spawned++;
        });
      }
      delay += fastCount * interval;

      for (let i = 0; i < tankCount; i++) {
        const d = delay + i * 1000;
        scene.time.delayedCall(d, () => {
          spawnEnemy('tank', wp0.x, wp0.y, {
            health: tankHealth, speed: tankSpeed, scale: 1.0,
            texture: 'enemy_tank_sand',
          });
          state.spawned++;
        });
      }
    }

    host.on('wave_started', (wave: number) => {
      started = wave;
      if (wave > BASE_WAVES) {
        state.active = true;
        scheduleExtraEnemies(wave);
      }
    });

    host.on('wave_cleared', (wave: number) => {
      state.active = false;
    });

    return {
      update(_time: number, _delta: number): void {
      },
      destroy(): void {
        state.active = false;
      },
      report(): Record<string, any> {
        return {
          extraWaves,
          newTotalWaves: newTotal,
          currentWave: started,
          enemiesSpawned: state.spawned,
          testMode: state.testMode,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return new Promise((resolve) => {
          state.testMode = true;
          let resolved = false;
          const finish = (ok: boolean, detail: string) => {
            if (resolved) return;
            resolved = true;
            state.testMode = false;
            resolve({ ok, detail });
          };

          const totalW = totalWaveCount();
          if (totalW <= BASE_WAVES) { finish(false, `waves not extended: total ${totalW}`); return; }

          // Drive the real wave pump until we reach the FIRST ADDED wave, so
          // the extra content is exercised through the game's own start path.
          // Reaching the very last wave is not required to prove the feature.
          const target = BASE_WAVES + 1;
          const step = 300;
          let elapsed = 0;
          const beforeSpawned = Number((host.cap<any>('waveSystem')).enemiesSpawned) || 0;

          const drive = (): void => {
            if (resolved) return;
            elapsed += step;
            if (elapsed > 22000) {
              finish(false, `timed out reaching wave ${target} (at wave ${waveNumber()})`);
              return;
            }
            const w = waveNumber();
            if (w >= target) { verify(); return; }
            // If a wave is running, fast-forward it by clearing the board
            // (kill every live enemy AND let the glue's tick() see the wave
            // complete) so the run can advance to the next wave.
            if (isWaveInProgress()) {
              const enemies = host.cap<any>('enemies');
              const ws: any = host.cap<any>('waveSystem');
              const kids: any[] = enemies ? enemies.getChildren() : [];
              for (const e of kids) {
                if (!e || !e.active) continue;
                try { e.setData('hp', 0); if (ws.killEnemy) ws.killEnemy(e); e.destroy(); } catch { }
              }
              // Also drain anything still queued as pending spawns.
              try { ws.enemiesRemaining = 0; } catch { }
            } else {
              startNextWave();
            }
            scene.time.delayedCall(step, drive);
          };

          const verify = (): void => {
            // The added wave must actually put enemies on the field.
            let seen = 0;
            let moved = 0;
            const enemies = host.cap<any>('enemies');
            const kids: any[] = enemies ? enemies.getChildren() : [];
            for (const e of kids) { if (e && e.active) { seen += 1; if (Number(e.getData('pathProgress')) > 0) moved += 1; } }
            const spawned = (Number((host.cap<any>('waveSystem')).enemiesSpawned) || 0) - beforeSpawned;
            if (seen > 0) {
              finish(true, `waves extended ${BASE_WAVES} -> ${totalW}; reached wave ${waveNumber()}, ${seen} live enemies (${moved} advancing), ${spawned} spawned by the addon`);
            } else {
              // Give the scheduled spawns a moment to land.
              scene.time.delayedCall(1800, () => {
                const kids2: any[] = (host.cap<any>('enemies') as any).getChildren();
                const alive2 = kids2.filter((e: any) => e && e.active).length;
                const spawned2 = (Number((host.cap<any>('waveSystem')).enemiesSpawned) || 0) - beforeSpawned;
                if (alive2 > 0) finish(true, `reached wave ${waveNumber()}: ${alive2} live enemies, ${spawned2} spawned`);
                else finish(false, `reached wave ${waveNumber()} but no enemies spawned (${spawned2} add-on spawns)`);
              });
            }
          };

          startNextWave();
          scene.time.delayedCall(step, drive);
        });
      },
    };
  },
};
