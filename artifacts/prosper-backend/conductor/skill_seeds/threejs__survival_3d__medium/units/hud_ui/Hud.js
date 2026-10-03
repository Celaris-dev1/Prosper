// Survival HUD: health + stamina, wood/stone, the clock (day N / night N), build palette with costs, objective.
import { el } from '../runtime/index.js';
import { KINDS, SHARPEN, canAfford } from '../build_system/Build.js';

export class Hud {
  constructor(game, { onPick, onSharpen }) {
    const ui = this.ui = game.ui;
    this.hp = ui.bar('tl', 'HP'); this.st = ui.bar('tl', 'STA');
    this.clock = ui.chip('tc', 'DAY', '1'); this.heart = ui.bar('tc', 'CAMP');
    this.wood = ui.chip('tr', 'WOOD', '0'); this.stone = ui.chip('tr', 'STONE', '0');
    this.buttons = {};
    const bar = el('div', { class: 'pr-chip', style: 'pointer-events:auto;gap:6px;padding:6px' });
    for (const [id, d] of Object.entries(KINDS)) {
      const cost = Object.entries(d.cost).map(([k, v]) => `${v}${k[0]}`).join(' ');
      const b = el('button', { class: 'pr-btn ghost', type: 'button', style: 'min-width:0;margin:0;padding:8px 12px;font-size:13px;letter-spacing:.05em', onClick: () => onPick(id) });
      b.innerHTML = `<b>${d.key}</b> ${d.name} <small>${cost}</small>`; this.buttons[id] = b; bar.append(b);
    }
    this.sharp = el('button', { class: 'pr-btn alt', type: 'button', style: 'min-width:0;margin:0;padding:8px 12px;font-size:13px', onClick: onSharpen }); bar.append(this.sharp);
    ui.slots.bottom.append(bar);
  }
  update({ hp, hpMax, stamina, staminaMax, day, night, isNight, left, nights, wood, stone, picked, sharp, heartHp, heartMax }) {
    this.hp.set(hp / hpMax); this.st.set(stamina / staminaMax); this.heart.set(heartHp / heartMax);
    this.clock.set(isNight ? `NIGHT ${night + 1}/${nights}` : `DAY ${day + 1}`); this.wood.set(wood); this.stone.set(stone);
    const res = { wood, stone };
    for (const [id, b] of Object.entries(this.buttons)) { b.style.opacity = canAfford(res, KINDS[id].cost) ? 1 : 0.45; b.style.outline = picked === id ? '2px solid var(--accent)' : 'none'; }
    this.sharp.textContent = sharp >= SHARPEN.max ? 'AXE MAX' : `[4] SHARPEN ${SHARPEN.cost}s`; this.sharp.style.opacity = sharp < SHARPEN.max && stone >= SHARPEN.cost ? 1 : 0.45;
  }
}
