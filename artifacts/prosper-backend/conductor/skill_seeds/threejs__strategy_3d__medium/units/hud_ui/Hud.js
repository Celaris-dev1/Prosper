// Tower defense HUD: wave / gold / lives chips, a build bar with the three towers, a selection panel (upgrade, sell)
// and the next-wave button. Buttons are real DOM so they work with mouse, touch and keyboard.
import { el } from '../runtime/index.js';
import { TOWERS, MAX_LEVEL, statsOf, upgradeCost } from '../tower_system/Towers.js';

export class Hud {
  constructor(game, { onPick, onUpgrade, onSell, onWave }) {
    const ui = this.ui = game.ui;
    this.wave = ui.chip('tl', 'WAVE', '0/0'); this.score = ui.chip('tl', 'SCORE', '0');
    this.gold = ui.chip('tr', 'GOLD', '0'); this.lives = ui.chip('tr', 'LIVES', '0');
    this.buttons = {};
    const bar = el('div', { class: 'pr-chip', style: 'pointer-events:auto;gap:6px;padding:6px' });
    for (const [id, d] of Object.entries(TOWERS)) {
      const b = el('button', { class: 'pr-btn ghost', type: 'button', title: d.info, style: 'min-width:0;margin:0;padding:8px 12px;font-size:13px;letter-spacing:.06em', onClick: () => onPick(id) });
      b.innerHTML = `<b>${d.key}</b> ${d.name.split(' ')[0]} <small>${d.cost}</small>`; this.buttons[id] = b; bar.append(b);
    }
    this.wavebtn = el('button', { class: 'pr-btn', type: 'button', style: 'min-width:0;margin:0;padding:8px 14px;font-size:13px', onClick: onWave, text: 'START WAVE [SPACE]' }); bar.append(this.wavebtn);
    this.panel = el('div', { class: 'pr-chip', style: 'pointer-events:auto;gap:8px;padding:6px 10px;display:none' });
    this.info = el('span', { style: 'font-size:13px' });
    this.up = el('button', { class: 'pr-btn alt', type: 'button', style: 'min-width:0;margin:0;padding:6px 12px;font-size:12px', onClick: onUpgrade });
    this.sell = el('button', { class: 'pr-btn ghost', type: 'button', style: 'min-width:0;margin:0;padding:6px 12px;font-size:12px', onClick: onSell });
    this.panel.append(this.info, this.up, this.sell);
    ui.slots.bottom.style.flexDirection = 'column'; ui.slots.bottom.style.alignItems = 'center'; ui.slots.bottom.append(this.panel, bar);
  }
  update({ wave, waves, gold, lives, score, picked, running, waitBonus, selected }) {
    this.wave.set(`${Math.max(0, wave + (running ? 1 : 0))}/${waves}`); this.gold.set(gold); this.lives.set(lives); this.score.set(score);
    for (const [id, b] of Object.entries(this.buttons)) { b.style.opacity = gold >= TOWERS[id].cost ? 1 : 0.45; b.style.outline = picked === id ? '2px solid var(--accent)' : 'none'; }
    this.wavebtn.style.display = running ? 'none' : ''; this.wavebtn.textContent = wave + 1 >= waves ? 'FINAL WAVE [SPACE]' : `WAVE ${wave + 2} [SPACE]` + (waitBonus > 0 ? ` +${waitBonus}g` : '');
    if (!selected) { this.panel.style.display = 'none'; return; }
    const t = selected, s = statsOf(t.type, t.level), cost = upgradeCost(t.type, t.level);
    this.panel.style.display = '';
    this.info.textContent = `${TOWERS[t.type].name} L${t.level} · dmg ${s.damage.toFixed(0)} · range ${s.range.toFixed(1)}`;
    this.up.style.display = t.level >= MAX_LEVEL ? 'none' : ''; this.up.textContent = `UPGRADE ${cost}g [U]`; this.up.style.opacity = gold >= cost ? 1 : 0.45;
    this.sell.textContent = `SELL +${t.sellValue}g [X]`;
  }
}
