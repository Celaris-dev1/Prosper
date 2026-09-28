import Phaser from 'phaser';
import type { AddonModule, AddonHost, AddonInstance } from '../host';
import { drawPips, clearPips } from './pips';

const PANEL_BG = 0x1b1b33;
const ACCENT = '#7fd8ff';

export const addon: AddonModule = {
  id: 'tower_upgrades',
  needs: ['scene', 'towerSystem', 'getGold', 'spendGold', 'addGold', 'addScore', 'enemies'],
  install(host: AddonHost, opts: Record<string, any>): AddonInstance {
    const scene: Phaser.Scene = host.scene;
    const towerSystem = host.cap<any>('towerSystem');
    const getGold = host.cap<() => number>('getGold');
    const spendGold = host.cap<(n: number) => boolean>('spendGold');

    const maxLevel = opts && typeof opts.maxLevel === 'number' ? opts.maxLevel : 5;
    const dmgMul = opts && typeof opts.damagePerLevel === 'number' ? opts.damagePerLevel : 1.6;
    const rngMul = opts && typeof opts.rangePerLevel === 'number' ? opts.rangePerLevel : 1.1;
    const rateMul = opts && typeof opts.fireRatePerLevel === 'number' ? opts.fireRatePerLevel : 0.9;

    const layer = scene.add.container(0, 0).setDepth(60);
    const overlays: Phaser.GameObjects.GameObject[] = [];
    let selected: any = null;
    let upgrades = 0;

    function sfx(key: string, vol: number): void {
      try { if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume: vol }); } catch { }
    }

    function upgradeCost(t: any, kind: string): number {
      const base = Math.max(20, Math.round((t.cost || 40) * 0.6));
      const lvl = Math.max(1, t.level || 1);
      return Math.round(base * lvl * (kind === 'dmg' ? 1.1 : kind === 'range' ? 0.8 : 1.0));
    }

    function stats(t: any): { dmg: number; rng: number; rate: number } {
      return { dmg: Math.round(t.damage || 0), rng: Math.round(t.range || 0), rate: Math.round(t.fireRate || 0) };
    }

    function closePanel(): void {
      for (const o of overlays) { try { o.destroy(); } catch { } }
      overlays.length = 0;
      if (selected) { try { selected.turret.setScale(0.85); } catch { } }
      selected = null;
    }

    function applyUpgrade(t: any, kind: string): boolean {
      if ((t.level || 1) >= maxLevel) return false;
      const cost = upgradeCost(t, kind);
      if (!spendGold(cost)) { flashNoGold(); return false; }
      t.level = (t.level || 1) + 1;
      if (kind === 'dmg') t.damage = Math.round((t.damage || 1) * dmgMul);
      else if (kind === 'range') t.range = Math.round((t.range || 100) * rngMul);
      else t.fireRate = Math.max(90, Math.round((t.fireRate || 500) * rateMul));
      upgrades += 1;
      t.turret.setTint(0xffffaa);
      scene.time.delayedCall(160, () => { if (t.turret && t.turret.active) t.turret.clearTint(); });
      sfx('sfx_upgrade', 0.3);
      try {
        const label = scene.add.text(t.x, t.y - 40, kind === 'dmg' ? 'DMG UP' : kind === 'range' ? 'RANGE UP' : 'RATE UP', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px', color: ACCENT, stroke: '#0b0820', strokeThickness: 4,
        }).setOrigin(0.5).setDepth(70);
        scene.tweens.add({ targets: label, y: t.y - 70, alpha: 0, duration: 700, onComplete: () => label.destroy() });
      } catch { }
      host.emit('tower_upgraded', t, t.type, t.level);
      return true;
    }

    function flashNoGold(): void {
      const label = scene.add.text(selected ? selected.x : 0, selected ? selected.y - 40 : 0, 'NOT ENOUGH GOLD', {
        fontFamily: 'Arial, sans-serif', fontSize: '13px', color: '#ff8a8a', stroke: '#0b0820', strokeThickness: 4,
      }).setOrigin(0.5).setDepth(70);
      scene.tweens.add({ targets: label, y: (selected ? selected.y - 40 : 0) - 26, alpha: 0, duration: 600, onComplete: () => label.destroy() });
      sfx('sfx_click', 0.15);
    }

    function mkBtn(x: number, y: number, w: number, h: number, label: string, onClick: () => void): Phaser.GameObjects.Text {
      const bg = scene.add.rectangle(x + w / 2, y + h / 2, w, h, PANEL_BG, 0.95)
        .setStrokeStyle(2, 0x7fd8ff, 0.9).setOrigin(0, 0);
      const txt = scene.add.text(x + w / 2, y + h / 2, label, {
        fontFamily: 'Arial, sans-serif', fontSize: '11px', color: '#ffffff',
      }).setOrigin(0.5).setInteractive({ useHandCursor: true });
      txt.on('pointerdown', (p: Phaser.Input.Pointer, lx: number, ly: number) => { onClick(); p.event && p.event.stopPropagation && p.event.stopPropagation(); });
      overlays.push(bg, txt);
      return txt;
    }

    function openPanel(t: any): void {
      closePanel();
      if (!t || !t.sprite || !t.sprite.active) return;
      selected = t;
      try { t.turret.setScale(1.05); } catch { }
      const s = stats(t);
      const lvl = t.level || 1;
      const maxed = lvl >= maxLevel;

      const w = 168, h = 116;
      const px = Phaser.Math.Clamp(t.x - w / 2, 4, scene.scale.width - w - 4);
      const py = Phaser.Math.Clamp(t.y - h - 34, 4, scene.scale.height - h - 40);
      const bg = scene.add.rectangle(px + w / 2, py + h / 2, w, h, 0x0b0820, 0.82)
        .setStrokeStyle(2, 0x7fd8ff, 0.9);
      overlays.push(bg);
      const title = scene.add.text(px + w / 2, py + 12, `${(t.type || 'tower').toUpperCase()} LV${lvl}/${maxLevel}`, {
        fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '12px', color: ACCENT,
      }).setOrigin(0.5);
      overlays.push(title);
      const info = scene.add.text(px + w / 2, py + 30, `DMG ${s.dmg}  RNG ${s.rng}  RT ${s.rate}`, {
        fontFamily: 'Arial, sans-serif', fontSize: '10px', color: '#dddddd',
      }).setOrigin(0.5);
      overlays.push(info);

      const by = py + 44, bw = (w - 16) / 3;
      if (maxed) {
        const t2 = scene.add.text(px + w / 2, by + 22, 'MAX LEVEL', {
          fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '14px', color: '#ffe47a',
        }).setOrigin(0.5);
        overlays.push(t2);
      } else {
        mkBtn(px + 6, by, bw, 34, `DMG\n${upgradeCost(t, 'dmg')}G`, () => { if (applyUpgrade(t, 'dmg')) openPanel(t); });
        mkBtn(px + 8 + bw, by, bw, 34, `RNG\n${upgradeCost(t, 'range')}G`, () => { if (applyUpgrade(t, 'range')) openPanel(t); });
        mkBtn(px + 10 + bw * 2, by, bw, 34, `RATE\n${upgradeCost(t, 'rate')}G`, () => { if (applyUpgrade(t, 'rate')) openPanel(t); });
      }
      sfx('sfx_click', 0.2);
    }

    // ── picking: click an existing tower to open its panel ───────────────
    function towerAt(px: number, py: number): any {
      const towers: any[] = towerSystem.towers || [];
      for (const t of towers) {
        if (!t || !t.sprite || !t.sprite.active) continue;
        if (Phaser.Math.Distance.Between(px, py, t.x, t.y) < 26) return t;
      }
      return null;
    }

    const onPointerDown = (pointer: Phaser.Input.Pointer): void => {
      if (!pointer) return;
      const t = towerAt(pointer.x, pointer.y);
      if (t) { openPanel(t); return; }
      if (selected) closePanel();
    };
    scene.input.on('pointerdown', onPointerDown);

    const onPlaced = (tower: any): void => {
      if (tower) { tower.level = tower.level || 1; drawPips(scene, tower, tower.level, maxLevel, layer); }
    };
    const onUpgraded = (tower: any): void => {
      if (tower) drawPips(scene, tower, tower.level || 1, maxLevel, layer);
    };
    const onSold = (tower: any): void => {
      if (tower) clearPips(layer, tower);
      if (tower && tower === selected) closePanel();
    };
    host.on('tower_placed', onPlaced);
    host.on('tower_upgraded', onUpgraded);
    host.on('tower_sold', onSold);

    // Draw pips for towers that already exist (e.g. after a restart).
    for (const t of (towerSystem.towers || [])) onPlaced(t);

    const instance: AddonInstance = {
      update(): void {
        // Keep pips under towers that exist and tidy up stale ones.
        const towers: any[] = towerSystem.towers || [];
        for (const t of towers) {
          if (!t || !t.sprite || !t.sprite.active) { clearPips(layer, t); continue; }
          const g = layer.getData(`pips_${t.gx}_${t.gy}`) as Phaser.GameObjects.Graphics | undefined;
          if (g && g.active) g.setPosition(0, 0);
        }
      },
      destroy(): void {
        scene.input.off('pointerdown', onPointerDown);
        host.off('tower_placed', onPlaced);
        host.off('tower_upgraded', onUpgraded);
        host.off('tower_sold', onSold);
        closePanel();
        try { layer.destroy(true); } catch { }
      },
      report(): Record<string, any> {
        const towers: any[] = towerSystem.towers || [];
        return {
          towers: towers.length,
          upgradesApplied: upgrades,
          maxLevel,
          selectedType: selected ? selected.type : null,
          selectedLevel: selected ? selected.level : 0,
        };
      },
      selfTest(): Promise<{ ok: boolean; detail: string }> {
        return new Promise((resolve) => {
          const towers: any[] = towerSystem.towers || [];
          if (!towers.length) {
            // Place one on a free pad so the feature is exercised for real.
            const pads: any[] = typeof (host.cap<any>('buildPads') || (() => [])) === 'function'
              ? (host.has('buildPads') ? host.cap<any>('buildPads')() : []) : [];
            if (!pads.length) { resolve({ ok: false, detail: 'no towers placed and no build pads available' }); return; }
            const pad = pads[0];
            const placed = towerSystem.placeTower('gun', pad.gx, pad.gy, pad.x, pad.y);
            if (!placed) { resolve({ ok: false, detail: 'could not place a test tower' }); return; }
            onPlaced(placed);
            towers.push(placed);
          }
          const t = towers[0];
          if (!t || !t.sprite || !t.sprite.active) { resolve({ ok: false, detail: 'test tower is not active' }); return; }

          const before = { level: t.level || 1, damage: t.damage, range: t.range, fireRate: t.fireRate };
          const addGold = host.has('addGold') ? host.cap<(n: number) => void>('addGold') : null;
          if (addGold) addGold(2000);
          const goldBefore = getGold();
          const cost = upgradeCost(t, 'dmg') + upgradeCost(t, 'range') + upgradeCost(t, 'rate');
          const paid = spendGold(cost);
          if (!paid) { resolve({ ok: false, detail: `could not afford upgrades (need ${cost}, have ${getGold()})` }); return; }
          const okD = applyUpgrade(t, 'dmg');
          const okR = applyUpgrade(t, 'range');
          const okF = applyUpgrade(t, 'rate');
          if (!okD || !okR || !okF) { resolve({ ok: false, detail: 'an upgrade was refused' }); return; }
          const lvlOk = (t.level || 0) === before.level + 3;
          const dmgOk = t.damage > before.damage;
          const rngOk = t.range > before.range;
          const rateOk = t.fireRate < before.fireRate;
          const pips = layer.getData(`pips_${t.gx}_${t.gy}`);
          const pipOk = !!pips && pips.active;
          const goldSpent = getGold() <= goldBefore;
          if (lvlOk && dmgOk && rngOk && rateOk && pipOk && goldSpent) {
            resolve({
              ok: true,
              detail: `upgraded ${t.type} lv${before.level}->${t.level}; dmg ${before.damage}->${t.damage}, range ${before.range}->${t.range}, rate ${before.fireRate}->${t.fireRate}; pips=${pipOk ? 'drawn' : 'missing'}`,
            });
          } else {
            resolve({
              ok: false,
              detail: `level ${lvlOk} dmg ${dmgOk} range ${rngOk} rate ${rateOk} pips ${pipOk} gold ${goldSpent}`,
            });
          }
        });
      },
    };
    return instance;
  },
};
