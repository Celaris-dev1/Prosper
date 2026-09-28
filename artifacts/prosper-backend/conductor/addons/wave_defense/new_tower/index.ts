import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';

export const addon: AddonModule = {
  id: 'new_tower',
  needs: ['scene', 'towerSystem', 'enemies', 'waypoints', 'spawnEnemy', 'registerTowerType', 'selectTowerType', 'getGold', 'spendGold', 'buildPads', 'addScore', 'waveSystem'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene: Phaser.Scene = host.scene;
    const towerSystem = host.cap<any>('towerSystem');
    const enemies = host.cap<Phaser.Physics.Arcade.Group>('enemies');
    const registerTowerType = host.cap<(t: string, c: any) => void>('registerTowerType');
    const selectTowerType = host.cap<(t: string) => void>('selectTowerType');
    const getGold = host.cap<() => number>('getGold');
    const buildPads = host.cap<() => Array<{ x: number; y: number; gx: number; gy: number }>>('buildPads');

    const typeId = (opts && typeof opts.typeId === 'string') ? opts.typeId : 'tesla';
    const name = (opts && typeof opts.name === 'string') ? opts.name : 'TESLA';
    const cost = (opts && typeof opts.cost === 'number') ? opts.cost : 85;
    const range = (opts && typeof opts.range === 'number') ? opts.range : 200;
    const fireRate = (opts && typeof opts.fireRate === 'number') ? opts.fireRate : 800;
    const damage = (opts && typeof opts.damage === 'number') ? opts.damage : 5;
    const chainTargets = (opts && typeof opts.chainTargets === 'number') ? opts.chainTargets : 3;
    const slowFactor = (opts && typeof opts.slowFactor === 'number') ? opts.slowFactor : 0.55;

    // Reuse a loaded turret texture; tint it so it reads as its own tower.
    const turretKey = scene.textures.exists('turret_frost') ? 'turret_frost'
      : scene.textures.exists('turret_gun') ? 'turret_gun' : 'tower_base';
    const projectileKey = scene.textures.exists('projectile_rocket') ? 'projectile_rocket'
      : scene.textures.exists('projectile_bullet') ? 'projectile_bullet' : 'projectile_shell';

    registerTowerType(typeId, {
      name, cost, range, fireRate, damage,
      projectileSpeed: 420,
      splash: true,           // hits a small cluster — reads as chain lightning
      slow: true,             // and slows them
      turretKey, projectileKey,
    });

    // ── build button (bottom bar, to the right of the built-in towers) ────
    const btnW = 120, btnH = 36;
    const bx = Math.min(scene.scale.width - 70, scene.scale.width / 2 + 200);
    const by = scene.scale.height - 22;
    const btnBg = scene.add.rectangle(bx, by, btnW, btnH, 0x2a2a4d, 0.95)
      .setStrokeStyle(2, 0x7fd8ff, 0.9).setDepth(30);
    const btn = scene.add.text(bx, by, `${name} (${cost}G)`, {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '16px', color: '#ffffff',
    }).setOrigin(0.5).setInteractive({ pixelSniff: false, useHandCursor: true }).setDepth(31);
    let selected = false;
    const setSel = (on: boolean): void => {
      selected = on;
      btn.setColor(on ? '#7fd8ff' : '#ffffff');
      btnBg.setFillStyle(on ? 0x3a5577 : 0x2a2a4d, 0.95);
    };
    btn.on('pointerdown', () => {
      selectTowerType(typeId);
      setSel(true);
      try { if (scene.cache.audio.exists('sfx_select')) scene.sound.play('sfx_select', { volume: 0.25 }); } catch { }
    });

    // ── chain-lightning visual on tesla towers ────────────────────────────
    const arcs: Phaser.GameObjects.Graphics[] = [];
    const lastShot: Record<number, number> = {};
    let chains = 0;
    let arcsPool: Phaser.GameObjects.Graphics = scene.add.graphics().setDepth(15);

    function nearestEnemies(x: number, y: number, n: number, exclude: any[]): any[] {
      const list: any[] = [];
      const kids: any[] = enemies ? enemies.getChildren() : [];
      for (const e of kids) {
        if (!e || !e.active) continue;
        if (exclude.indexOf(e) >= 0) continue;
        list.push(e);
      }
      list.sort((a, b) =>
        Phaser.Math.Distance.Between(x, y, a.x, a.y) - Phaser.Math.Distance.Between(x, y, b.x, b.y));
      return list.slice(0, n);
    }

    function drawChain(from: any, targets: any[]): void {
      const g = scene.add.graphics().setDepth(15);
      let prev = from;
      for (const t of targets) {
        // jagged bolt between prev and t
        const steps = 6;
        g.lineStyle(2, 0x9fe8ff, 0.9);
        g.beginPath();
        g.moveTo(prev.x, prev.y);
        for (let i = 1; i <= steps; i++) {
          const u = i / steps;
          const nx = prev.x + (t.x - prev.x) * u + (i % 2 ? 6 : -6);
          const ny = prev.y + (t.y - prev.y) * u + (i % 2 ? -5 : 5);
          g.lineTo(nx, ny);
        }
        g.strokePath();
        prev = t;
      }
      arcs.push(g);
      chains += 1;
      scene.tweens.add({ targets: g, alpha: 0, duration: 180, onComplete: () => {
        const i = arcs.indexOf(g); if (i >= 0) arcs.splice(i, 1);
        try { g.destroy(); } catch { }
      } });
    }

    function updateArcs(): void {
      const towers: any[] = towerSystem.towers || [];
      for (const t of towers) {
        if (!t || t.type !== typeId || !t.sprite || !t.sprite.active) continue;
        const shot = t.lastShot || 0;
        if (lastShot[t.gx + '_' + t.gy] === shot) continue;
        lastShot[t.gx + '_' + t.gy] = shot;
        // Find what it just hit (nearest in range) and chain to a couple more.
        const first = nearestEnemies(t.x, t.y, 1, []);
        if (first.length) {
          const others = nearestEnemies(first[0].x, first[0].y, chainTargets, [first[0]]);
          drawChain(t, [first[0], ...others.slice(0, chainTargets - 1)]);
        }
      }
    }

    const instance: AddonInstance = {
      update(): void {
        updateArcs();
      },
      destroy(): void {
        for (const g of arcs) { try { g.destroy(); } catch { } }
        arcs.length = 0;
        try { arcsPool.destroy(); } catch { }
        try { btn.destroy(); } catch { }
        try { btnBg.destroy(); } catch { }
        // Undo the selection so the built-in towers stay placeable.
        if (selected) { try { selectTowerType('gun'); } catch { } }
      },
      report(): Record<string, any> {
        const towers: any[] = towerSystem.towers || [];
        const teslas = towers.filter((t: any) => t && t.type === typeId);
        return {
          typeId, cost, registered: true,
          teslaTowers: teslas.length,
          chainsDrawn: chains,
          selected,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return new Promise((resolve) => {
          // Place one for real through the game's own placement path and prove
          // it fires a real projectile at a real enemy.
          const towers: any[] = towerSystem.towers || [];
          let tesla = towers.find((t: any) => t && t.type === typeId);
          if (!tesla) {
            const pads = buildPads();
            const used = new Set(towers.map((t: any) => `${t.gx},${t.gy}`));
            const pad = pads.find((p: any) => !used.has(`${p.gx},${p.gy}`));
            if (!pad) { resolve({ ok: false, detail: 'no free build pad for the tesla tower' }); return; }
            const spendGold = host.cap<(n: number) => boolean>('spendGold');
            if (!spendGold(cost)) { resolve({ ok: false, detail: `not enough gold (need ${cost}, have ${getGold()})` }); return; }
            const placed = towerSystem.placeTower(typeId, pad.gx, pad.gy, pad.x, pad.y);
            if (!placed || !placed.sprite || !placed.sprite.active) { resolve({ ok: false, detail: 'placeTower refused the new type' }); return; }
            tesla = placed;
          }
          const t: any = tesla;
          if (!t.sprite || !t.sprite.active) { resolve({ ok: false, detail: 'tesla tower is not active' }); return; }
          // Stats must match what we registered.
          const statsOk = Math.round(t.range) === range && Math.round(t.damage) === damage;
          if (!statsOk) { resolve({ ok: false, detail: `registered stats not applied: range ${t.range}/${range} damage ${t.damage}/${damage}` }); return; }

          // Put a real enemy on the path and wait for the tower to shoot it.
          const wp0 = host.cap<{ x: number; y: number }[]>('waypoints');
          const spawnEnemy = host.cap<(k: string, x: number, y: number, d: any) => any>('spawnEnemy');
          const start = (wp0 && wp0[0]) || { x: t.x, y: t.y };
          const prey = spawnEnemy('soldier', start.x, start.y, { health: 200, speed: 40, scale: 1.3, texture: 'enemy_green' });
          if (!prey || !prey.active) { resolve({ ok: false, detail: 'could not spawn a test enemy' }); return; }
          const hpBefore = Number(prey.getData('hp')) || 0;
          const shotBefore = t.lastShot || 0;
          // Move the prey into range immediately so the shot lands fast.
          try { prey.setPosition(t.x + 40, t.y); } catch { }
          scene.time.delayedCall(60, () => { try { prey.setPosition(t.x + 40, t.y); } catch { } });

          const deadline = Date.now() + 12000;
          const poll = (): void => {
            if (Date.now() > deadline) {
              resolve({ ok: false, detail: `tesla never fired (lastShot ${shotBefore}->${t.lastShot})` });
              return;
            }
            const fired = (t.lastShot || 0) !== shotBefore;
            const hpNow = Number(prey.getData('hp'));
            const dealt = hpNow < hpBefore;
            if (fired && dealt) {
              // Clean up the test enemy so it does not leak and cost a life.
              try { const ws = host.cap<any>('waveSystem'); if (ws && ws.killEnemy) ws.killEnemy(prey); } catch { }
              try { if (prey.active) prey.destroy(); } catch { }
              resolve({ ok: true, detail: `tesla placed, fired, damaged the test enemy ${hpBefore}->${hpNow}; chains=${chains}` });
              return;
            }
            if (fired || dealt) { scene.time.delayedCall(120, poll); return; }
            scene.time.delayedCall(120, poll);
          };
          scene.time.delayedCall(150, poll);
        });
      },
    };
    return instance;
  },
};
