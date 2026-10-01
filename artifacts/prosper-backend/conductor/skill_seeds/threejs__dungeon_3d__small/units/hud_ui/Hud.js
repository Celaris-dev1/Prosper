// Dungeon HUD: health and stamina bars, keys/potions/coins, floor, plus a canvas minimap of the explored cells.
import { TILE } from '../dungeon_system/Gen.js';

export class Hud {
  constructor(game) {
    const ui = this.ui = game.ui;
    this.hp = ui.bar('tl', 'HP'); this.st = ui.bar('tl', 'STA');
    this.floor = ui.chip('tc', 'FLOOR', '1'); this.coins = ui.chip('tr', 'GOLD', '0');
    this.keys = ui.chip('tr', 'KEY', '–'); this.potions = ui.chip('tr', 'POTION [Q]', '1');
    this.boss = ui.bar('bottom', 'BOSS'); this.boss.el.style.display = 'none';
    this.map = document.createElement('canvas'); this.map.width = this.map.height = 132;
    this.map.style.cssText = 'position:fixed;right:14px;bottom:14px;width:132px;height:132px;border-radius:10px;border:1px solid var(--accent);background:rgba(4,6,16,.7);z-index:11;display:none';
    document.body.append(this.map); this.mctx = this.map.getContext('2d');
  }
  show(on) { this.map.style.display = on ? 'block' : 'none'; }
  update({ hp, hpMax, stamina, staminaMax, floor, floors, coins, keys, potions, boss }) {
    this.hp.set(hp / hpMax); this.st.set(stamina / staminaMax);
    this.floor.set(`${floor}/${floors}`); this.coins.set(coins); this.keys.set(keys ? '✔' : '–'); this.potions.set(potions);
    this.boss.el.style.display = boss ? '' : 'none'; if (boss) this.boss.set(Math.max(0, boss.hp) / boss.maxHp);
  }
  minimap(dungeon, hero, enemies) {
    const c = this.mctx, S = 3, w = dungeon.w, h = dungeon.h, ox = Math.round(hero.pos.x / 2 - 22), oy = Math.round(hero.pos.z / 2 - 22);
    c.clearRect(0, 0, 132, 132);
    for (let y = 0; y < 44; y++) for (let x = 0; x < 44; x++) {
      const gx = x + ox, gy = y + oy; if (gx < 0 || gy < 0 || gx >= w || gy >= h || !dungeon.revealed[gy][gx]) continue;
      c.fillStyle = dungeon.cells[gy][gx] === TILE.FLOOR ? '#5a6190' : '#1c2038'; c.fillRect(x * S, y * S, S, S);
    }
    const dot = (px, pz, col, r = 2) => { c.fillStyle = col; c.beginPath(); c.arc((px / 2 - ox) * S, (pz / 2 - oy) * S, r, 0, 7); c.fill(); };
    const [gx, gy] = dungeon.cell(dungeon.gate.x, dungeon.gate.z); if (dungeon.revealed[gy] && dungeon.revealed[gy][gx]) dot(dungeon.gate.x, dungeon.gate.z, dungeon.gate.open ? '#6f6' : '#fc3', 3);
    for (const e of enemies) if (!e.dead && e.alerted) dot(e.pos.x, e.pos.z, '#f55');
    dot(hero.pos.x, hero.pos.z, '#fff', 2.5);
  }
}
