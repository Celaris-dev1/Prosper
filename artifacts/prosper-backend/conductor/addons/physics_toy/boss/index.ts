// boss: a 'king' target with HP enthroned in an appended fortress level.
// Kills arrive via enemy_killed; while HP remains the king is re-enthroned
// through spawnEnemy, so the level only clears once he is truly defeated.
import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { buildBossLevel, ANCHOR, BOSS_VARIANT } from './fortress';
import type { MImage } from './selftest';
import { runSelfTest } from './selftest';

export type BossState = 'idle' | 'active' | 'defeated';

const GOLD = 0xffd24a;

function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  try {
    if (scene.cache.audio.exists(key)) { scene.sound.play(key, { volume }); }
  } catch { /* ignore */ }
}

export const addon: AddonModule = {
  id: 'boss',
  needs: ['scene', 'addLevels', 'startLevel', 'getLevelIndex',
    'getTotalLevels', 'getEnemies', 'damageEnemy', 'spawnEnemy'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.scene;
    const o = opts || {};
    const maxHp = Math.max(2, Math.min(9, Math.floor(Number(o.bossHp) || 4)));
    const bonus = Number(o.bonus) || 1000;
    const bossShots = Math.floor(Number(o.bossShots) || 8);

    const startLevel = host.cap<(i: number) => void>('startLevel');
    const getLevelIndex = host.cap<() => number>('getLevelIndex');
    const getEnemies = host.cap<() => MImage[]>('getEnemies');
    const damageEnemy = host.cap<(t: MImage, i: number) => boolean>('damageEnemy');
    const spawnEnemy = host.cap<(x: number, y: number, v?: string) => MImage | null>('spawnEnemy');
    host.cap<(l: unknown[], s?: number[]) => void>('addLevels')([buildBossLevel()], [bossShots]);
    const bossIndex = host.cap<() => number>('getTotalLevels')() - 1;

    let state: BossState = 'idle';
    let hp = maxHp;
    let spawned = false;
    let defeated = false;
    let destroyed = false;
    let boss: MImage | null = null;
    let stompAt = 0;
    const junk: Phaser.GameObjects.GameObject[] = [];

    const bar = scene.add.graphics().setDepth(25).setVisible(false);
    const nameText = scene.add.text(0, 0, 'BOSS KING', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '16px',
      color: '#ffd24a', stroke: '#0b0820', strokeThickness: 4,
    }).setOrigin(0.5).setDepth(25).setVisible(false);

    function track(g: Phaser.GameObjects.GameObject): void { junk.push(g); }

    function banner(text: string, color = '#ffd24a'): void {
      try {
        const t = scene.add.text(scene.scale.width / 2, scene.scale.height * 0.3, text, {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '44px',
          color, stroke: '#0b0820', strokeThickness: 8,
        }).setOrigin(0.5).setDepth(40).setAlpha(0).setScale(0.6);
        track(t);
        scene.tweens.add({
          targets: t, alpha: 1, scale: 1.1, duration: 350, ease: 'Back.out',
          onComplete: () => {
            scene.time.delayedCall(900, () => {
              scene.tweens.add({
                targets: t, alpha: 0, duration: 350,
                onComplete: () => { try { t.destroy(); } catch { /* ignore */ } },
              });
            });
          },
        });
      } catch { /* ignore */ }
    }

    function boomFx(x: number, y: number, scale: number): void {
      try {
        const key = scene.textures.exists('explosion') ? 'explosion' : 'projectile';
        const fx = scene.add.image(x, y, key).setDepth(20).setScale(0.3);
        track(fx);
        scene.tweens.add({
          targets: fx, scale, alpha: 0, duration: 500, ease: 'Quad.out',
          onComplete: () => { try { fx.destroy(); } catch { /* ignore */ } },
        });
      } catch { /* ignore */ }
    }

    function dress(e: MImage): void {
      try {
        e.setData('isBoss', true);
        e.setTint(GOLD);
        e.setScale(1.25);
        e.setDepth(10);
      } catch { /* ignore */ }
    }

    function drawBar(): void {
      try {
        bar.clear();
        if (state !== 'active' || !boss || !boss.active) { return; }
        const w = 130;
        const x = boss.x - w / 2;
        const y = boss.y - 62;
        bar.fillStyle(0x1a0b2e, 0.85);
        bar.fillRect(x - 2, y - 2, w + 4, 14);
        bar.fillStyle(0xc22e2e, 1);
        bar.fillRect(x, y, w, 10);
        bar.fillStyle(0x7dffb0, 1);
        bar.fillRect(x, y, w * Math.max(0, hp / maxHp), 10);
        nameText.setPosition(boss.x, y - 16);
      } catch { /* ignore */ }
    }

    function showBar(v: boolean): void {
      try {
        bar.setVisible(v);
        nameText.setVisible(v);
        if (!v) { bar.clear(); }
      } catch { /* ignore */ }
    }

    function possess(): void {
      try {
        let best: MImage | null = null;
        let bestD = 170;
        for (const e of getEnemies()) {
          if (!e || !e.active) { continue; }
          const d = Math.hypot(e.x - ANCHOR.x, e.y - ANCHOR.y);
          if (d < bestD) { bestD = d; best = e; }
        }
        if (!best) { return; }
        boss = best;
        hp = maxHp;
        state = 'active';
        defeated = false;
        spawned = true;
        dress(boss);
        banner('BOSS KING!', '#ffd24a');
        scene.cameras.main.shake(250, 0.006);
        sfx(scene, 'sfx_powerup', 0.4);
        try {
          boss.setScale(0.2);
          scene.tweens.add({ targets: boss, scale: 1.25, duration: 600, ease: 'Back.out' });
        } catch { try { boss.setScale(1.25); } catch { /* ignore */ } }
        showBar(true);
        drawBar();
        stompAt = scene.time.now + 3500;
      } catch { /* ignore */ }
    }

    function clearBoss(): void {
      state = 'idle';
      boss = null;
      showBar(false);
    }

    function respawn(sameHp: boolean): void {
      try {
        const e = spawnEnemy(ANCHOR.x, ANCHOR.y - 20, BOSS_VARIANT);
        if (!e) { return; }
        boss = e;
        if (!sameHp) { hp = Math.max(1, hp - 1); }
        dress(boss);
        try {
          boss.setScale(0.2);
          scene.tweens.add({ targets: boss, scale: 1.25, duration: 450, ease: 'Back.out' });
        } catch { try { boss.setScale(1.25); } catch { /* ignore */ } }
        showBar(true);
        drawBar();
      } catch { /* ignore */ }
    }

    function defeat(x: number, y: number): void {
      state = 'defeated';
      defeated = true;
      boss = null;
      showBar(false);
      try {
        boomFx(x, y, 2.2);
        boomFx(x - 50, y - 30, 1.4);
        boomFx(x + 50, y - 30, 1.4);
        scene.cameras.main.shake(400, 0.009);
        sfx(scene, 'sfx_break', 0.5);
        sfx(scene, 'sfx_win', 0.4);
        banner('BOSS DOWN! +' + bonus, '#7dffb0');
        host.addScore(bonus);
        host.emit('boss_defeated', bossIndex, bonus);
      } catch { /* ignore */ }
    }

    function onKilled(target: MImage): void {
      if (destroyed || state !== 'active') { return; }
      try {
        if (!target || !target.getData('isBoss')) { return; }
        const x = target.x;
        const y = target.y;
        if (hp > 1) {
          respawn(false);
          sfx(scene, 'sfx_hit', 0.4);
          try {
            const nb = boss;
            if (nb) {
              nb.setTintFill(0xffffff);
              scene.time.delayedCall(140, () => {
                try { if (!destroyed && nb.active) { nb.setTint(GOLD); } } catch { /* ignore */ }
              });
            }
          } catch { /* ignore */ }
          banner('THE KING ENDURES!', '#ffb14a');
        } else {
          defeat(x, y);
        }
      } catch { /* ignore */ }
    }

    function onLevel(idx: number): void {
      if (destroyed) { return; }
      if (idx === bossIndex) { possess(); } else if (state !== 'defeated') { clearBoss(); }
    }
    host.on('level_started', onLevel);
    host.on('enemy_killed', onKilled);

    // Telegraphed stomp: expanding ring, then a harmless debris shower.
    function stomp(now: number): void {
      if (state !== 'active' || !boss || !boss.active || now < stompAt) { return; }
      stompAt = now + 4200;
      try {
        const ring = scene.add.circle(boss.x, boss.y, 20).setStrokeStyle(4, 0xffd24a, 1).setDepth(24);
        track(ring);
        scene.tweens.add({
          targets: ring, radius: 130, alpha: 0, duration: 500, ease: 'Quad.out',
          onComplete: () => {
            try { ring.destroy(); } catch { /* ignore */ }
            try {
              scene.cameras.main.shake(180, 0.004);
              sfx(scene, 'sfx_hit', 0.2);
              const key = scene.textures.exists('debris_wood') ? 'debris_wood' : 'explosion';
              for (let i = 0; i < 3; i++) {
                const d = scene.add.image(
                  (boss as MImage).x + (i - 1) * 60, (boss as MImage).y - 140, key,
                ).setDepth(15).setScale(0.6).setAlpha(0.9);
                track(d);
                scene.tweens.add({
                  targets: d, y: d.y + 150, alpha: 0, duration: 600, ease: 'Quad.in',
                  onComplete: () => { try { d.destroy(); } catch { /* ignore */ } },
                });
              }
            } catch { /* ignore */ }
          },
        });
      } catch { /* ignore */ }
    }

    if (getLevelIndex() === bossIndex) { possess(); }

    return {
      update(_time: number, _delta: number): void {
        try {
          if (destroyed || state !== 'active') { return; }
          if (!boss || !boss.active || getEnemies().indexOf(boss) < 0) {
            // Fell out of the world (silent fall): re-enthroned, same HP.
            const tagged = getEnemies().filter((e) => e && e.active && e.getData('isBoss'))[0];
            boss = tagged || null;
            if (!boss && getLevelIndex() === bossIndex) { respawn(true); }
          }
          drawBar();
          stomp(scene.time.now);
        } catch { /* ignore */ }
      },
      destroy(): void {
        destroyed = true;
        try { host.off('level_started', onLevel); } catch { /* ignore */ }
        try { host.off('enemy_killed', onKilled); } catch { /* ignore */ }
        try { bar.destroy(); } catch { /* ignore */ }
        try { nameText.destroy(); } catch { /* ignore */ }
        for (const g of junk) {
          try { scene.tweens.killTweensOf(g); } catch { /* ignore */ }
          try { g.destroy(); } catch { /* ignore */ }
        }
        junk.length = 0;
        boss = null;
      },
      report(): Record<string, any> {
        return {
          bossIndex, bossSpawned: spawned, bossHp: hp, maxHp,
          state, defeated, anchor: { ...ANCHOR },
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return runSelfTest({
          scene, host, startLevel, getLevelIndex, getEnemies, damageEnemy,
          bossIndex, maxHp, bonus,
          findBoss: () => boss && boss.active ? boss : null,
          isDestroyed: () => destroyed,
          getState: () => state,
          wasDefeated: () => defeated,
        });
      },
    };
  },
};
