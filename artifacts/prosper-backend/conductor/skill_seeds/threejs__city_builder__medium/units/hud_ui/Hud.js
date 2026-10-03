// Hexhaven HUD: day / population chips, resource chips with daily rates, a build bar (six buildings + demolish + speed) and a hint line.
// Buttons are real DOM so they work with mouse, touch and keyboard.
import { el } from '../runtime/index.js';
import { BUILDINGS, ORDER } from '../city_system/City.js';

const costText = (c) => Object.entries(c).map(([k, v]) => `${v}${k[0]}`).join(' ');

export class Hud {
  constructor(game, { onPick, onDemolish, onSpeed }) {
    const ui = this.ui = game.ui;
    this.day = ui.chip('tl', 'DAY', '0/0'); this.pop = ui.chip('tl', 'CITIZENS', '0/0');
    this.res = { coins: ui.chip('tr', 'COINS', '0'), wood: ui.chip('tr', 'WOOD', '0'), stone: ui.chip('tr', 'STONE', '0'), food: ui.chip('tr', 'FOOD', '0') };
    this.buttons = {};
    const bar = el('div', { class: 'pr-chip', style: 'pointer-events:auto;gap:6px;padding:6px;flex-wrap:wrap;justify-content:center' });
    for (const id of ORDER) {
      const d = BUILDINGS[id];
      const b = el('button', { class: 'pr-btn ghost', type: 'button', title: d.info, style: 'min-width:0;margin:0;padding:8px 10px;font-size:12px;letter-spacing:.04em', onClick: () => onPick(id) });
      this.buttons[id] = b; bar.append(b);
    }
    this.dem = el('button', { class: 'pr-btn alt', type: 'button', title: 'Demolish a building (refunds half)', style: 'min-width:0;margin:0;padding:8px 10px;font-size:12px', onClick: onDemolish, text: 'DEMOLISH [X]' });
    this.speed = el('button', { class: 'pr-btn', type: 'button', style: 'min-width:0;margin:0;padding:8px 10px;font-size:12px', onClick: onSpeed, text: 'SPEED 1x [F]' });
    bar.append(this.dem, this.speed);
    this.hint = el('div', { class: 'pr-chip', style: 'font-size:12px;padding:5px 10px;opacity:.9' });
    ui.slots.bottom.style.flexDirection = 'column'; ui.slots.bottom.style.alignItems = 'center'; ui.slots.bottom.append(this.hint, bar);
  }
  update(city, { picked, demolish, speed, hint }) {
    this.day.set(`${city.day}/${city.limit}`); this.pop.set(`${city.pop}/${city.goal}  (homes ${city.housing()})`);
    const r = city.rates(), f = (v) => (v >= 0 ? '+' : '') + v.toFixed(1);
    for (const k of Object.keys(this.res)) this.res[k].set(`${Math.floor(city.res[k])} ${f(r[k])}`);
    for (const id of ORDER) {
      const b = this.buttons[id], d = BUILDINGS[id], ok = city.affordable(id);
      b.innerHTML = `<b>${d.key}</b> ${d.name} <small>${costText(city.cost(id))}</small>`;
      b.style.opacity = ok ? 1 : 0.45; b.style.outline = picked === id ? '2px solid var(--accent)' : 'none';
    }
    this.dem.style.outline = demolish ? '2px solid var(--accent)' : 'none'; this.speed.textContent = `SPEED ${speed}x [F]`;
    this.hint.textContent = hint || (picked ? BUILDINGS[picked].info : demolish ? 'Click a building to demolish it' : 'Pick a building (1-6), then click a hex');
  }
}
