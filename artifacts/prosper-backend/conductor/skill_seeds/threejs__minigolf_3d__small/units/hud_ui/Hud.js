// Mini golf HUD: hole and par, strokes on this hole, the round so far against par, a power meter while charging,
// and a scorecard shown between holes and at the end.
import { el } from '../runtime/index.js';

export const NAMES = { '-3': 'ALBATROSS', '-2': 'EAGLE', '-1': 'BIRDIE', 0: 'PAR', 1: 'BOGEY', 2: 'DOUBLE BOGEY', 3: 'TRIPLE BOGEY' };
export const callName = (strokes, par) => (strokes === 1 ? 'HOLE IN ONE!' : NAMES[strokes - par] || `+${strokes - par}`);

export class Hud {
  constructor(game) {
    const ui = this.ui = game.ui;
    this.hole = ui.chip('tl', 'HOLE', '1'); this.par = ui.chip('tl', 'PAR', '2');
    this.strokes = ui.chip('tc', 'STROKES', '0'); this.total = ui.chip('tr', 'ROUND', 'E');
    this.power = ui.bar('bottom', 'POWER'); this.power.el.style.visibility = 'hidden';
    this.card = el('div', { class: 'pr-chip', style: 'position:absolute;left:50%;top:52%;transform:translate(-50%,-50%);display:none;flex-direction:column;align-items:stretch;gap:4px;padding:12px 16px;white-space:normal' });
    ui.root.append(this.card);
  }
  update({ hole, holes, par, strokes, toPar, charging, power }) {
    this.hole.set(`${hole + 1}/${holes}`); this.par.set(par); this.strokes.set(strokes);
    this.total.set(toPar === 0 ? 'E' : (toPar > 0 ? '+' : '') + toPar);
    this.power.el.style.visibility = charging ? 'visible' : 'hidden'; this.power.set(power);
  }
  showCard(rows, show = true) {
    this.card.style.display = show ? 'flex' : 'none'; if (!show) return;
    const head = '<tr><th>HOLE</th>' + rows.map((r, i) => `<th>${i + 1}</th>`).join('') + '<th>TOT</th></tr>';
    const par = '<tr><td>PAR</td>' + rows.map((r) => `<td>${r.par}</td>`).join('') + `<td>${rows.reduce((s, r) => s + r.par, 0)}</td></tr>`;
    const me = '<tr><td>YOU</td>' + rows.map((r) => `<td style="color:${r.strokes == null ? 'inherit' : r.strokes < r.par ? 'var(--accent2)' : r.strokes > r.par ? '#ff8a7a' : 'var(--accent)'}">${r.strokes ?? '-'}</td>`).join('') +
      `<td>${rows.reduce((s, r) => s + (r.strokes || 0), 0)}</td></tr>`;
    this.card.innerHTML = `<small>SCORECARD</small><table style="border-collapse:collapse;font-size:13px;text-align:center" cellpadding="3">${head}${par}${me}</table>`;
  }
}
