// special_shots: bomb / splitter / heavy projectiles, picked per shot (keys
// 1-4 or auto-cycle), current type shown on the HUD. Uses only seed textures.
import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { ORDER, TINT, HINT, NORMAL_SCALE, NORMAL_DENSITY } from './shots';
import { anyBody, sfx, tex, boomFx } from './shots';
import type { ShotType, MImage } from './shots';
import { runSelfTest } from './selftest';

interface Shard { img: MImage; born: number; life: number }

export const addon: AddonModule = {
  id: 'special_shots',
  needs: ['scene', 'getProjectile', 'launchProjectile', 'resetProjectile',
    'getEnemies', 'getBlocks', 'damageEnemy', 'damageBlock'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene = host.scene;
    const o = opts || {};
    const blastRadius = Number(o.blastRadius) || 120;
    const shardLife = Number(o.shardLifeMs) || 2200;
    const heavyDensity = Number(o.heavyDensity) || 0.02;
    const cycle = o.cycle !== false;

    const getProjectile = host.cap<() => MImage | null>('getProjectile');
    const getEnemies = host.cap<() => MImage[]>('getEnemies');
    const getBlocks = host.cap<() => MImage[]>('getBlocks');
    const damageEnemy = host.cap<(t: MImage, i: number) => boolean>('damageEnemy');
    const damageBlock = host.cap<(t: MImage, i: number) => boolean>('damageBlock');

    let current: ShotType = 'normal';
    let destroyed = false;
    const used: Record<ShotType, number> = { normal: 0, bomb: 0, splitter: 0, heavy: 0 };
    let detonations = 0;
    let shardsSpawned = 0;
    let splitAttempts = 0;
    const shards: Shard[] = [];
    const pendingSplits: Array<{ img: MImage; delay: number }> = [];
    let armedBomb: MImage | null = null;
    let tapArmed = false;

    const label = scene.add.text(scene.scale.width / 2, 44, HINT.normal, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '20px',
      color: '#ffffff', stroke: '#0b0820', strokeThickness: 5,
    }).setOrigin(0.5, 0).setDepth(30);

    function refreshHud(): void {
      try { label.setText(HINT[current]); } catch { /* ignore */ }
    }

    function paintResting(): void {
      try {
        const p = getProjectile();
        if (!p || !p.active || p.getData('launched')) { return; }
        const t = TINT[current];
        if (t === null) { p.clearTint(); } else { p.setTint(t); }
      } catch { /* ignore */ }
    }

    function selectType(t: ShotType): void {
      if (ORDER.indexOf(t) < 0 || destroyed) { return; }
      current = t;
      refreshHud();
      paintResting();
    }

    function flashText(msg: string, color = '#ffe47a'): void {
      try {
        const t = scene.add.text(scene.scale.width / 2, scene.scale.height * 0.3, msg, {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '34px',
          color, stroke: '#0b0820', strokeThickness: 8,
        }).setOrigin(0.5).setDepth(40);
        scene.tweens.add({
          targets: t, y: t.y - 50, alpha: 0, duration: 700, ease: 'Quad.out',
          onComplete: () => { try { t.destroy(); } catch { /* ignore */ } },
        });
      } catch { /* ignore */ }
    }

    function detonate(x: number, y: number): void {
      try {
        detonations++;
        boomFx(scene, x, y, 1.6);
        sfx(scene, 'sfx_break', 0.4);
        sfx(scene, 'sfx_hit', 0.3);
        for (const e of getEnemies()) {
          if (e && e.active && Math.hypot(e.x - x, e.y - y) <= blastRadius) { damageEnemy(e, 99); }
        }
        for (const b of getBlocks()) {
          if (b && b.active && Math.hypot(b.x - x, b.y - y) <= blastRadius) {
            for (let k = 0; k < 3 && b.active; k++) { if (damageBlock(b, 99)) { break; } }
          }
        }
        flashText('BOOM!');
      } catch { /* ignore */ }
    }

    function onTap(): void {
      tapArmed = false;
      try {
        if (armedBomb && armedBomb.active) {
          const p = armedBomb;
          armedBomb = null;
          detonate(p.x, p.y);
        } else { armedBomb = null; }
      } catch { armedBomb = null; }
    }

    function armTap(): void {
      if (tapArmed) { return; }
      tapArmed = true;
      try { scene.input.once('pointerdown', onTap); } catch { tapArmed = false; }
    }

    function split(p: MImage): void {
      if (destroyed || !p.active || !p.getData('launched')) { return; }
      try {
        const b = anyBody(p);
        const vx = (b && b.velocity && b.velocity.x) || 0;
        const vy = (b && b.velocity && b.velocity.y) || 0;
        const sp = Math.max(6, Math.hypot(vx, vy));
        const base = Math.atan2(vy, vx);
        for (const da of [-0.35, 0.35]) {
          const img = scene.matter.add.image(p.x, p.y, tex(scene, 'projectile')) as MImage;
          if (!img || !img.body) { continue; }
          const bd = img.body as any;
          bd.restitution = 0.4;
          bd.friction = 0.005;
          bd.frictionAir = 0.001;
          bd.label = 'projectile';
          img.setScale(0.45);
          img.setDepth(10);
          img.setTint(TINT.splitter as number);
          img.setData('isProjectile', true);
          img.setData('launched', true);
          img.setVelocity(Math.cos(base + da) * sp, Math.sin(base + da) * sp);
          shards.push({ img, born: scene.time.now, life: shardLife });
          shardsSpawned++;
        }
        flashText('SPLIT!', '#9fe8ff');
        sfx(scene, 'sfx_release', 0.25);
      } catch { /* ignore */ }
    }

    function arm(p: MImage | null): void {
      if (!p || !p.active) { return; }
      try {
        // Bomb and splitter can be armed mid-flight; heavy/normal only affect resting projectile.
        if (current !== 'bomb' && current !== 'splitter' && p.getData('launched')) { return; }
        if (current === 'bomb') {
          p.setTint(TINT.bomb as number);
          armedBomb = p;
          armTap();
        } else if (current === 'heavy') {
          p.setScale(1.0);
          p.setTint(TINT.heavy as number);
          const b = anyBody(p);
          if (b) { (Phaser.Physics.Matter as any).Matter.Body.setDensity(b, heavyDensity); }
          flashText('HEAVY!', '#d9c2ff');
        } else if (current === 'splitter') {
          p.setTint(TINT.splitter as number);
          pendingSplits.push({ img: p, delay: 350 });
        } else {
          p.clearTint();
          p.setScale(NORMAL_SCALE);
          const b = anyBody(p);
          if (b) { (Phaser.Physics.Matter as any).Matter.Body.setDensity(b, NORMAL_DENSITY); }
        }
      } catch { /* ignore */ }
    }

    function onCollide(event: any): void {
      if (!armedBomb || !armedBomb.active) { return; }
      try {
        for (const pair of event.pairs || []) {
          const a = (pair.bodyA as any).gameObject as MImage | undefined;
          const b = (pair.bodyB as any).gameObject as MImage | undefined;
          let other: MImage | undefined;
          if (a === armedBomb) { other = b; } else if (b === armedBomb) { other = a; } else { continue; }
          if (!other || !other.active || other === armedBomb) { continue; }
          const av = (pair.bodyA as any).velocity || { x: 0, y: 0 };
          const bv = (pair.bodyB as any).velocity || { x: 0, y: 0 };
          if (Math.hypot(av.x - bv.x, av.y - bv.y) > 3) {
            const p = armedBomb;
            armedBomb = null;
            detonate(p.x, p.y);
            return;
          }
        }
      } catch { /* ignore */ }
    }

    function onShot(): void {
      if (destroyed) { return; }
      try {
        used[current]++;
        arm(getProjectile());
        if (cycle) { selectType(ORDER[(ORDER.indexOf(current) + 1) % ORDER.length]); }
      } catch { /* ignore */ }
    }
    host.on('shot_launched', onShot);

    const keyFns: Array<{ key: string; fn: () => void }> = [];
    for (const t of ORDER) {
      const fn = (): void => selectType(t);
      const key = t === 'normal' ? 'ONE' : t === 'bomb' ? 'TWO' : t === 'splitter' ? 'THREE' : 'FOUR';
      keyFns.push({ key: 'keydown-' + key, fn });
      try { scene.input.keyboard?.on('keydown-' + key, fn); } catch { /* ignore */ }
    }
    try { scene.matter.world.on('collisionstart', onCollide); } catch { /* ignore */ }
    refreshHud();
    paintResting();

    return {
      update(_time: number, delta: number): void {
        try {
          paintResting();
          const now = scene.time.now;
          for (let i = shards.length - 1; i >= 0; i--) {
            const s = shards[i];
            if (!s.img.active || now - s.born > s.life) {
              try { s.img.destroy(); } catch { /* ignore */ }
              shards.splice(i, 1);
            }
          }
          if (armedBomb && !armedBomb.active) { armedBomb = null; }
          // Process pending splitter projectiles
          for (let i = pendingSplits.length - 1; i >= 0; i--) {
            const ps = pendingSplits[i];
            ps.delay -= delta;
            if (ps.delay <= 0) {
              pendingSplits.splice(i, 1);
              const p = ps.img;
              if (destroyed || !p.active || !p.getData('launched')) { continue; }
              splitAttempts++;
              try {
                const b = anyBody(p);
                const vx = (b && b.velocity && b.velocity.x) || 0;
                const vy = (b && b.velocity && b.velocity.y) || 0;
                const sp = Math.max(6, Math.hypot(vx, vy));
                const base = Math.atan2(vy, vx);
                for (const da of [-0.35, 0.35]) {
                  const img = scene.matter.add.image(p.x, p.y, tex(scene, 'projectile')) as MImage;
                  if (!img || !img.body) { continue; }
                  const bd = img.body as any;
                  bd.restitution = 0.4;
                  bd.friction = 0.005;
                  bd.frictionAir = 0.001;
                  bd.label = 'projectile';
                  img.setScale(0.45);
                  img.setDepth(10);
                  img.setTint(TINT.splitter as number);
                  img.setData('isProjectile', true);
                  img.setData('launched', true);
                  img.setVelocity(Math.cos(base + da) * sp, Math.sin(base + da) * sp);
                  shards.push({ img, born: Date.now(), life: shardLife });
                  shardsSpawned++;
                }
                flashText('SPLIT!', '#9fe8ff');
                sfx(scene, 'sfx_release', 0.25);
              } catch { /* ignore */ }
            }
          }
        } catch { /* ignore */ }
      },
      destroy(): void {
        destroyed = true;
        try { host.off('shot_launched', onShot); } catch { /* ignore */ }
        try { scene.matter.world.off('collisionstart', onCollide); } catch { /* ignore */ }
        for (const k of keyFns) {
          try { scene.input.keyboard?.off(k.key, k.fn); } catch { /* ignore */ }
        }
        try { scene.input.off('pointerdown', onTap); } catch { /* ignore */ }
        for (const s of shards) {
          try { s.img.destroy(); } catch { /* ignore */ }
        }
        shards.length = 0;
        armedBomb = null;
        try { label.destroy(); } catch { /* ignore */ }
      },
      report(): Record<string, any> {
        return {
          current, used: { ...used }, detonations,
          shardsSpawned, shardsActive: shards.filter((s) => s.img.active).length,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return runSelfTest({
          scene, host, selectType, arm,
          getProjectile: host.cap<() => MImage | null>('getProjectile'),
          launchProjectile: host.cap<(vx: number, vy: number) => void>('launchProjectile'),
          resetProjectile: host.cap<() => void>('resetProjectile'),
          getEnemies, getBlocks, damageEnemy, damageBlock,
          counts: () => ({ detonations, shardsSpawned, splitAttempts }),
          isDestroyed: () => destroyed,
          forceSplit: () => {
            let processed = 0;
            for (const ps of pendingSplits) {
              const p = ps.img;
              if (destroyed || !p.active || !p.getData('launched')) { continue; }
              splitAttempts++;
              processed++;
              try {
                const b = anyBody(p);
                const vx = (b && b.velocity && b.velocity.x) || 0;
                const vy = (b && b.velocity && b.velocity.y) || 0;
                const sp = Math.max(6, Math.hypot(vx, vy));
                const base = Math.atan2(vy, vx);
                for (const da of [-0.35, 0.35]) {
                  const img = scene.matter.add.image(p.x, p.y, tex(scene, 'projectile')) as MImage;
                  if (!img || !img.body) { continue; }
                  const bd = img.body as any;
                  bd.restitution = 0.4;
                  bd.friction = 0.005;
                  bd.frictionAir = 0.001;
                  bd.label = 'projectile';
                  img.setScale(0.45);
                  img.setDepth(10);
                  img.setTint(TINT.splitter as number);
                  img.setData('isProjectile', true);
                  img.setData('launched', true);
                  img.setVelocity(Math.cos(base + da) * sp, Math.sin(base + da) * sp);
                  shards.push({ img, born: Date.now(), life: shardLife });
                  shardsSpawned++;
                }
                flashText('SPLIT!', '#9fe8ff');
                sfx(scene, 'sfx_release', 0.25);
              } catch { /* ignore */ }
            }
            pendingSplits.length = 0;
            return processed;
          },
        });
      },
    };
  },
};
