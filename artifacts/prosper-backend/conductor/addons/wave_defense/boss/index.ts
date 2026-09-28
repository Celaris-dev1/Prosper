import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { BossConfig, BossState, pickTexture, sfx, telegraph } from './bosskit';

export const addon: AddonModule = {
  id: 'boss',
  needs: ['scene', 'waypoints', 'enemies', 'spawnEnemy', 'waveSystem', 'waveNumber', 'isWaveInProgress', 'addScore', 'addGold'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene: Phaser.Scene = host.scene;
    const waypoints = host.cap<{ x: number; y: number }[]>('waypoints');
    const spawnEnemy = host.cap<(kind: string, x: number, y: number, def: any) => any>('spawnEnemy');
    const waveSystem = host.cap<any>('waveSystem');
    const waveNumber = host.cap<() => number>('waveNumber');
    const addScore = host.cap<(n: number) => void>('addScore');
    const addGold = host.cap<(n: number) => void>('addGold');

    const cfg: BossConfig = {
      bossWave: opts && typeof opts.bossWave === 'number' ? opts.bossWave : 8,
      bossHealth: opts && typeof opts.bossHealth === 'number' ? opts.bossHealth : 40,
      bossSpeed: opts && typeof opts.bossSpeed === 'number' ? opts.bossSpeed : 28,
      shieldHealth: opts && typeof opts.shieldHealth === 'number' ? opts.shieldHealth : 15,
      minionCount: opts && typeof opts.minionCount === 'number' ? opts.minionCount : 3,
      spawnInterval: opts && typeof opts.spawnInterval === 'number' ? opts.spawnInterval : 9000,
    };

    const bossTex = pickTexture(scene, ['enemy_boss', 'enemy_tank_sand', 'enemy_tank_green'], 'enemy_boss');
    const state: BossState = {
      sprite: null, hp: 0, maxHp: cfg.bossHealth, shield: cfg.shieldHealth,
      maxShield: cfg.shieldHealth, wave: 0, defeated: false, spawned: false,
    };

    let bar: Phaser.GameObjects.Graphics | null = null;
    let barText: Phaser.GameObjects.Text | null = null;
    let minionTimer: Phaser.Time.TimerEvent | null = null;
    let kills = 0;
    let selfTesting = false;
    const timers: Phaser.Time.TimerEvent[] = [];

    function drawBar(): void {
      if (!bar) return;
      const s = state.sprite;
      bar.clear();
      if (!s || !s.active || state.defeated) { return; }
      const w = 260, h = 16, x = Math.max(6, Math.min(scene.scale.width - w - 6, s.x - w / 2));
      const y = Math.max(6, s.y - 92);
      bar.fillStyle(0x0b0820, 0.85); bar.fillRect(x - 3, y - 3, w + 6, h + 6);
      bar.lineStyle(2, 0xffffff, 0.8); bar.strokeRect(x - 3, y - 3, w + 6, h + 6);
      const ratio = Math.max(0, Math.min(1, state.hp / state.maxHp));
      bar.fillStyle(ratio > 0.35 ? 0x7dffb0 : ratio > 0.15 ? 0xffcc44 : 0xff5555, 1);
      bar.fillRect(x, y, w * ratio, h);
      if (state.shield > 0) {
        const sRatio = Math.max(0, Math.min(1, state.shield / state.maxShield));
        bar.fillStyle(0x7fd8ff, 1); bar.fillRect(x, y - 9, w * sRatio, 6);
      }
      if (barText) {
        barText.setPosition(x + w / 2, y + h / 2 + 1);
        barText.setText(`BOSS ${Math.ceil(state.hp)}/${state.maxHp}` + (state.shield > 0 ? ` +${Math.ceil(state.shield)}` : ''));
      }
    }

    function spawnMinions(): void {
      const s = state.sprite;
      if (!s || !s.active || state.defeated) return;
      const wp0 = waypoints[0] || { x: s.x, y: s.y };
      telegraph(scene, s.x, s.y, 0xff8800, 'SPAWNING');
      sfx(scene, 'sfx_explode', 0.25);
      for (let i = 0; i < cfg.minionCount; i++) {
        scene.time.delayedCall(i * 260, () => {
          if (state.defeated) return;
          spawnEnemy('soldier', wp0.x, wp0.y, {
            health: 2, speed: 95, scale: 1.3, texture: 'enemy_brown',
          });
        });
      }
    }

    function spawnBoss(wave: number): Phaser.Physics.Arcade.Image | null {
      const wp0 = waypoints[0];
      if (!wp0) return null;
      if (!scene.textures.exists(bossTex)) return null;
      const boss = spawnEnemy('boss', wp0.x, wp0.y, {
        health: cfg.bossHealth, speed: cfg.bossSpeed, scale: 2.4, texture: bossTex,
      });
      if (!boss || !boss.active) return null;
      state.sprite = boss;
      state.hp = cfg.bossHealth;
      state.maxHp = cfg.bossHealth;
      state.shield = cfg.shieldHealth;
      state.maxShield = cfg.shieldHealth;
      state.wave = wave;
      state.defeated = false;
      state.spawned = true;
      boss.setDepth(8);
      boss.setData('isBoss', true);
      host.emit('boss_spawned', boss, wave);
      // Entrance: fade + grow in, so the player sees it arrive.
      boss.setAlpha(0).setScale(0.6);
      scene.tweens.add({ targets: boss, alpha: 1, scale: 2.4, duration: 700, ease: 'Back.easeOut' });
      if (state.shield > 0) {
        const aura = scene.add.circle(boss.x, boss.y, 58, 0x7fd8ff, 0.16).setDepth(7);
        boss.setData('aura', aura);
        scene.tweens.add({ targets: aura, scale: 1.12, alpha: 0.28, duration: 900, yoyo: true, repeat: -1 });
      }
      telegraph(scene, boss.x, boss.y, 0xff2255, 'BOSS INCOMING');
      sfx(scene, 'sfx_explode', 0.4);
      if (minionTimer) { minionTimer.remove(false); minionTimer = null; }
      minionTimer = scene.time.addEvent({
        delay: cfg.spawnInterval, loop: true,
        callback: () => { if (!state.defeated) spawnMinions(); },
      });
      timers.push(minionTimer);
      if (bar) bar.destroy();
      if (barText) barText.destroy();
      bar = scene.add.graphics().setDepth(50);
      barText = scene.add.text(0, 0, '', {
        fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '12px', color: '#ffffff', stroke: '#1a1a1a', strokeThickness: 3,
      }).setOrigin(0.5).setDepth(51);
      drawBar();
      return boss;
    }

    function defeatBoss(): void {
      if (state.defeated) return;
      state.defeated = true;
      const s = state.sprite;
      kills += 1;
      if (minionTimer) { minionTimer.remove(false); minionTimer = null; }
      if (s) {
        sfx(scene, 'sfx_explode', 0.5);
        const aura = s.getData('aura');
        if (aura) { try { aura.destroy(); } catch { } s.setData('aura', null); }
        // Retire the boss through the wave system's real kill path so the
        // enemy counter is decremented, the kill bounty is paid, and the wave
        // can complete. A killed enemy is not re-processed by killEnemy.
        const deathX = s.x;
        const deathY = s.y;
        try { waveSystem.killEnemy(s); } catch { }
        try { s.destroy(); } catch { }
        state.sprite = null;
        // Death effect: expanding shockwave rings, drawn independently of the
        // sprite so nothing is left walking the path after the kill.
        for (let i = 0; i < 5; i++) {
          const ring = scene.add.circle(deathX, deathY, 10 + i * 4, 0xffd166, 0.9)
            .setStrokeStyle(3, 0xfff2b2, 0.9).setDepth(30);
          scene.tweens.add({
            targets: ring, radius: 34 + i * 20, alpha: 0, duration: 420 + i * 110, delay: i * 120,
            onComplete: () => { try { ring.destroy(); } catch { } },
          });
        }
        try { scene.cameras.main.shake(400, 0.012); } catch { }
      }
      if (bar) { bar.destroy(); bar = null; }
      if (barText) { barText.destroy(); barText = null; }
      state.hp = 0;
      addScore(500);
      addGold(200);
      host.emit('boss_defeated', state.wave);
    }

    // The game decrements the enemy's `hp` data field; we watch it each frame
    // to drive the hit flash, the shield and the defeat.
    function syncFromEnemy(): void {
      const s = state.sprite;
      if (!s || !s.active || state.defeated) return;
      const hp = Number(s.getData('hp')) || 0;
      const prev = state.hp;
      state.hp = hp;
      // Shield eats the first hits until it is gone.
      if (state.shield > 0 && hp < prev) {
        const absorbed = prev - hp;
        if (absorbed > 0) {
          state.shield = Math.max(0, state.shield - Math.ceil(absorbed * 0.5));
          if (s.getData('hp') !== undefined) s.setData('hp', hp + Math.ceil(absorbed * 0.5));
          state.hp = Number(s.getData('hp')) || 0;
        }
      }
      if (hp <= 0) { defeatBoss(); return; }
      if (state.hp < prev) {
        // Hit flash.
        s.setTintFill(0xffffff);
        scene.time.delayedCall(70, () => { if (s.active) s.clearTint(); });
      }
      drawBar();
    }

    // ── wave hook: spawn the boss when the boss wave starts ──────────────
    const onWaveStarted = (wave: number): void => {
      if (state.spawned && !state.defeated) return;
      if (wave < cfg.bossWave) return;
      spawnBoss(wave);
    };
    host.on('wave_started', onWaveStarted);

    const instance: AddonInstance = {
      update(_time: number, _delta: number): void {
        const s = state.sprite;
        if (!s || !s.active) {
          if (state.spawned && !state.defeated) {
            // The boss vanished (leaked or killed outside our path).
            state.sprite = null;
            if (bar) { bar.destroy(); bar = null; }
            if (barText) { barText.destroy(); barText = null; }
          }
          return;
        }
        syncFromEnemy();
        const aura = s.getData('aura');
        if (aura && aura.active) aura.setPosition(s.x, s.y);
        if (bar && bar.active) drawBar();
      },
      destroy(): void {
        host.off('wave_started', onWaveStarted);
        for (const t of timers) { try { t.remove(false); } catch { } }
        timers.length = 0;
        minionTimer = null;
        if (bar) { try { bar.destroy(); } catch { } bar = null; }
        if (barText) { try { barText.destroy(); } catch { } barText = null; }
        const s = state.sprite;
        if (s) {
          const aura = s.getData('aura');
          if (aura) { try { aura.destroy(); } catch { } }
          // The boss sprite belongs to the game's enemy group; if the scene
          // never started, make sure it is not left behind.
          if (s.active) { try { s.destroy(); } catch { } }
        }
        state.sprite = null;
      },
      report(): Record<string, any> {
        return {
          bossSpawned: state.spawned && !state.defeated,
          bossHp: Math.max(0, Math.round(state.hp)),
          bossMaxHp: state.maxHp,
          bossShield: Math.max(0, Math.round(state.shield)),
          bossWave: state.wave || cfg.bossWave,
          bossesDefeated: kills,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return new Promise((resolve) => {
          let done = false;
          const finish = (ok: boolean, detail: string): void => {
            if (done) return;
            done = true;
            selfTesting = false;
            resolve({ ok, detail });
          };
          selfTesting = true;
          const scoreBefore = Number((host.state && host.state.score) || 0);

          // Spawn the boss right now through the same path the game uses.
          const boss = state.defeated || !state.sprite ? spawnBoss(Math.max(cfg.bossWave, waveNumber() || cfg.bossWave)) : state.sprite;
          if (!boss || !boss.active) { finish(false, 'boss did not spawn (missing texture or waypoints)'); return; }
          if (!(boss.getData('hp') > 0)) { finish(false, 'boss spawned with no hp'); return; }

          // Damage it to 0 through the same data field the towers write.
          const step = Math.max(1, Math.ceil(state.maxHp / 6));
          let ticks = 0;
          const hitter = scene.time.addEvent({
            delay: 320, loop: true,
            callback: () => {
              ticks += 1;
              if (!boss.active) { hitter.remove(false); return; }
              const hp = Number(boss.getData('hp')) || 0;
              const next = hp - step;
              boss.setData('hp', next);
              if (next <= 0) {
                hitter.remove(false);
                boss.setData('hp', 0);
                // Let our update() notice the 0 and run the real defeat path.
                scene.time.delayedCall(200, () => {
                  const stillThere = state.sprite && state.sprite.active;
                  const gained = Number((host.state && host.state.score) || 0) - scoreBefore;
                  if (state.defeated && !stillThere) {
                    finish(true, `boss spawned (hp ${state.maxHp}), damaged to 0, defeated; score +${gained}`);
                  } else if (state.defeated) {
                    finish(true, `boss defeated (score +${gained})`);
                  } else {
                    finish(false, 'boss reached 0 hp but the defeat path did not run');
                  }
                });
              }
            },
          });
          timers.push(hitter);
          scene.time.delayedCall(20000, () => { try { hitter.remove(false); } catch { } finish(false, 'self-test timed out'); });
        });
      },
    };
    return instance;
  },
};

