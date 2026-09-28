// tnt_bonus: red explosive crates staged near each tower. A real projectile
// (or heavy debris) impact sets them off; neighbours chain-detonate. Damage
// goes through the glue's own damageEnemy/damageBlock, so score + HUD update.
import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { runSelfTest } from './selftest';
import type { MImage } from './selftest';

interface Crate {
  img: MImage;
  tag: Phaser.GameObjects.Text;
  consumed: boolean;
  sparkAt: number;
  test: boolean;
}

function sfx(scene: Phaser.Scene, key: string, volume = 0.3): void {
  try {
    if (scene.cache.audio.exists(key)) { scene.sound.play(key, { volume }); }
  } catch { /* ignore */ }
}

function tex(scene: Phaser.Scene, ...keys: string[]): string {
  for (const k of keys) {
    try { if (scene.textures.exists(k)) { return k; } } catch { /* ignore */ }
  }
  return keys[keys.length - 1];
}

export const addon: AddonModule = {
  id: 'tnt_bonus',
  needs: ['scene', 'getProjectile', 'launchProjectile', 'resetProjectile',
    'startLevel', 'getLevelIndex', 'getEnemies', 'getBlocks', 'damageEnemy', 'damageBlock'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.scene;
    const o = opts || {};
    const count = Math.max(1, Math.min(4, Math.floor(Number(o.count) || 2)));
    const blastRadius = Number(o.blastRadius) || 130;
    const chainDelay = Number(o.chainDelayMs) || 130;

    const getBlocks = host.cap<() => MImage[]>('getBlocks');
    const getEnemies = host.cap<() => MImage[]>('getEnemies');
    const damageEnemy = host.cap<(t: MImage, i: number) => boolean>('damageEnemy');
    const damageBlock = host.cap<(t: MImage, i: number) => boolean>('damageBlock');

    let destroyed = false;
    let spawned = 0;
    let detonated = 0;
    let testDetonated = 0;
    let chains = 0;
    let stageToken = 0;
    const crates: Crate[] = [];

    function destroyCrate(c: Crate): void {
      try { scene.tweens.killTweensOf(c.img); } catch { /* ignore */ }
      try { c.img.destroy(); } catch { /* ignore */ }
      try { c.tag.destroy(); } catch { /* ignore */ }
    }

    function clearCrates(): void {
      for (const c of crates) { destroyCrate(c); }
      crates.length = 0;
    }

    function spawnCrateAt(x: number, y: number, isTest = false): boolean {
      try {
        const img = scene.matter.add.image(
          Phaser.Math.Clamp(x, 60, 900), y, tex(scene, 'stone_square', 'stone_small', 'projectile'),
        ) as MImage;
        if (!img || !img.body) { return false; }
        const bd = img.body as any;
        bd.friction = 0.4;
        bd.frictionAir = 0.01;
        bd.restitution = 0.1;
        bd.label = 'tnt';
        // Static mount: the crate never drifts or topples — only real
        // impacts (shots, shards, crashing debris) can set it off.
        try {
          (Phaser.Physics.Matter as any).Matter.Body.setStatic(bd, true);
        } catch { /* ignore */ }
        img.setScale(0.8);
        img.setDepth(9);
        img.setTint(0xff3b30);
        img.setData('isTnt', true);
        const tag = scene.add.text(img.x, img.y - 30, 'TNT', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px',
          color: '#ff6a5e', stroke: '#0b0820', strokeThickness: 4,
        }).setOrigin(0.5).setDepth(26);
        const rec: Crate = { img, tag, consumed: false, sparkAt: scene.time.now + 400, test: isTest };
        img.setData('tntRec', rec);
        scene.tweens.add({
          targets: img, scale: 0.88, duration: 480, yoyo: true, repeat: -1, ease: 'Sine.inOut',
        });
        crates.push(rec);
        spawned++;
        return true;
      } catch { return false; }
    }

    function stageForLevel(): void {
      clearCrates();
      stageToken++;
      const tok = stageToken;
      // Stage after the tower settles so crates never spawn into motion.
      try {
        scene.time.delayedCall(1500, () => {
          if (destroyed || tok !== stageToken) { return; }
          doStage();
        });
      } catch { doStage(); }
    }

    function doStage(): void {
      try {
        const blocks = getBlocks().filter((b) => b && b.active);
        if (blocks.length === 0 || destroyed) { return; }
        let minX = 960;
        let maxX = 0;
        for (const b of blocks) { minX = Math.min(minX, b.x); maxX = Math.max(maxX, b.x); }
        const mid = (minX + maxX) / 2;
        const xs = count >= 3 ? [minX - 90, maxX + 90, mid] : [minX - 90, maxX + 90];
        const clearOf = (x: number, y: number): boolean => {
          for (const b of blocks) {
            if (Math.hypot(b.x - x, b.y - y) < 62) { return false; }
          }
          return true;
        };
        for (let i = 0; i < count; i++) {
          const x = Math.max(60, Math.min(900, xs[i % xs.length]));
          if (clearOf(x, 486)) {
            if (spawnCrateAt(x, 486)) {
              // Spawn poof so late-staged crates read as arriving.
              try {
                const puff = scene.add.image(x, 486,
                  scene.textures.exists('explosion') ? 'explosion' : 'projectile')
                  .setDepth(19).setScale(0.2).setAlpha(0.7);
                scene.tweens.add({
                  targets: puff, scale: 0.9, alpha: 0, duration: 350, ease: 'Quad.out',
                  onComplete: () => { try { puff.destroy(); } catch { /* ignore */ } },
                });
              } catch { /* ignore */ }
            }
          }
        }
      } catch { /* ignore */ }
    }

    function detonate(rec: Crate, chained: boolean): void {
      if (destroyed || rec.consumed) { return; }
      rec.consumed = true;
      if (chained) { chains++; }
      detonated++;
      if (rec.test) { testDetonated++; }
      try {
        const x = rec.img.x;
        const y = rec.img.y;
        destroyCrate(rec);
        const fx = scene.add.image(x, y, tex(scene, 'explosion', 'projectile'))
          .setDepth(20).setScale(0.35);
        scene.tweens.add({
          targets: fx, scale: 1.8, alpha: 0, duration: 500, ease: 'Quad.out',
          onComplete: () => { try { fx.destroy(); } catch { /* ignore */ } },
        });
        scene.cameras.main.shake(200, 0.006);
        sfx(scene, 'sfx_break', 0.45);
        sfx(scene, 'sfx_hit', 0.3);
        const label = scene.add.text(x, y - 40, 'BOOM!', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '30px',
          color: '#ffb14a', stroke: '#0b0820', strokeThickness: 7,
        }).setOrigin(0.5).setDepth(40);
        scene.tweens.add({
          targets: label, y: y - 90, alpha: 0, duration: 700, ease: 'Quad.out',
          onComplete: () => { try { label.destroy(); } catch { /* ignore */ } },
        });
        for (const e of getEnemies()) {
          if (e && e.active && Math.hypot(e.x - x, e.y - y) <= blastRadius) { damageEnemy(e, 99); }
        }
        for (const b of getBlocks()) {
          if (b && b.active && Math.hypot(b.x - x, b.y - y) <= blastRadius) {
            for (let k = 0; k < 3 && b.active; k++) { if (damageBlock(b, 99)) { break; } }
          }
        }
        for (const other of crates.slice()) {
          if (!other.consumed && other.img.active
            && Math.hypot(other.img.x - x, other.img.y - y) <= blastRadius * 0.8) {
            const o2 = other;
            scene.time.delayedCall(chainDelay, () => detonate(o2, true));
          }
        }
      } catch { /* ignore */ }
    }

    function onCollide(event: any): void {
      if (destroyed) { return; }
      try {
        for (const pair of event.pairs || []) {
          const a = (pair.bodyA as any).gameObject as MImage | undefined;
          const b = (pair.bodyB as any).gameObject as MImage | undefined;
          let rec: Crate | undefined;
          let other: MImage | undefined;
          if (a && a.active && a.getData('isTnt')) {
            rec = a.getData('tntRec') as Crate; other = b;
          } else if (b && b.active && b.getData('isTnt')) {
            rec = b.getData('tntRec') as Crate; other = a;
          } else { continue; }
          if (!rec || rec.consumed || !other || !other.active) { continue; }
          const av = (pair.bodyA as any).velocity || { x: 0, y: 0 };
          const bv = (pair.bodyB as any).velocity || { x: 0, y: 0 };
          const impulse = Math.hypot(av.x - bv.x, av.y - bv.y);
          // Only a FLYING projectile sets TNT off: drifting blocks, settled
          // debris and the holstered ball can lean on a crate all day.
          // (Blast neighbours still chain via detonate directly.)
          if (!other.getData('isProjectile') || !other.getData('launched')) { continue; }
          if (impulse > 2.5) {
            detonate(rec, false);
            return;
          }
        }
      } catch { /* ignore */ }
    }

    function spark(c: Crate, now: number): void {
      if (c.consumed || !c.img.active || now < c.sparkAt) { return; }
      c.sparkAt = now + 700;
      try {
        const s = scene.add.image(c.img.x, c.img.y - 24,
          tex(scene, 'trajectory_dot', 'explosion')).setDepth(16).setScale(0.35);
        scene.tweens.add({
          targets: s, y: s.y - 34, alpha: 0, duration: 500, ease: 'Quad.out',
          onComplete: () => { try { s.destroy(); } catch { /* ignore */ } },
        });
      } catch { /* ignore */ }
    }

    function onLevel(): void { if (!destroyed) { stageForLevel(); } }
    host.on('level_started', onLevel);
    try { scene.matter.world.on('collisionstart', onCollide); } catch { /* ignore */ }
    stageForLevel();

    return {
      update(_time: number, _delta: number): void {
        try {
          const now = scene.time.now;
          for (let i = crates.length - 1; i >= 0; i--) {
            const c = crates[i];
            if (c.consumed || !c.img.active) {
              if (!c.consumed) { destroyCrate(c); }
              crates.splice(i, 1);
              continue;
            }
            if (c.img.y > 620) {
              c.consumed = true;
              destroyCrate(c);
              crates.splice(i, 1);
              continue;
            }
            try { c.tag.setPosition(c.img.x, c.img.y - 30); } catch { /* ignore */ }
            spark(c, now);
          }
        } catch { /* ignore */ }
      },
      destroy(): void {
        destroyed = true;
        try { host.off('level_started', onLevel); } catch { /* ignore */ }
        try { scene.matter.world.off('collisionstart', onCollide); } catch { /* ignore */ }
        clearCrates();
      },
      report(): Record<string, any> {
        return {
          spawned, detonated, testDetonated, chainReactions: chains,
          live: crates.filter((c) => !c.consumed && c.img.active).length,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return runSelfTest({
          scene, host,
          spawnCrateAt: (x: number, y: number) => spawnCrateAt(x, y, true),
          getProjectile: host.cap<() => MImage | null>('getProjectile'),
          launchProjectile: host.cap<(vx: number, vy: number) => void>('launchProjectile'),
          resetProjectile: host.cap<() => void>('resetProjectile'),
          startLevel: host.cap<(i: number) => void>('startLevel'),
          getLevelIndex: host.cap<() => number>('getLevelIndex'),
          getEnemies, getBlocks, damageEnemy, damageBlock,
          blastRadius,
          counts: () => ({ spawned, detonated, testDetonated }),
          isDestroyed: () => destroyed,
        });
      },
    };
  },
};
