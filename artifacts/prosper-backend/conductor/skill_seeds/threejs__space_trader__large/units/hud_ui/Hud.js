// Starlane HUD on the runtime's UI kit: credits, hold, fuel, hull, the nearest station with a pointer, a radar, and the trade panel shown while docked.
import { el } from '../runtime/index.js';
import { GOODS, GOOD_IDS, FUEL_PRICE, REPAIR_PRICE, CARGO_UPGRADE } from '../economy_system/Market.js';

const css = `
.st-panel{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;background:rgba(2,3,10,.72);pointer-events:auto;overflow:auto;padding:12px}
.st-panel.hidden{display:none}
.st-card{width:min(720px,100%);max-height:100%;overflow:auto;background:var(--panel);border:1px solid color-mix(in srgb,var(--accent) 50%,transparent);border-radius:14px;padding:14px 16px;backdrop-filter:blur(8px)}
.st-card h2{margin:0 0 2px;letter-spacing:.2em;color:var(--accent);font-size:clamp(18px,4.5vw,28px)}
.st-card p{margin:0 0 8px;opacity:.8;font-size:.9em}
.st-status{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.st-row{display:grid;grid-template-columns:minmax(110px,1.6fr) auto auto;gap:8px;align-items:center;padding:6px 0;border-top:1px solid rgba(255,255,255,.08)}
.st-row b{letter-spacing:.06em}.st-row .tag{margin-left:6px;font-size:.78em;padding:1px 6px;border-radius:6px}.tag.cheap{background:#1d6b3a}.tag.dear{background:#8a3a1d}
.st-price{opacity:.85;font-size:.88em}.st-have{font-weight:800;min-width:2.5ch;text-align:center}
.st-btns{display:flex;gap:4px;flex-wrap:wrap;justify-content:flex-end}
.st-card button{min-width:44px;min-height:40px;padding:6px 10px;font:700 13px var(--font);letter-spacing:.06em;color:var(--ink);background:rgba(255,255,255,.1);border:1px solid rgba(255,255,255,.28);border-radius:8px;cursor:pointer}
.st-card button:hover:not(:disabled),.st-card button:focus-visible{background:rgba(255,255,255,.22);outline:2px solid #fff}
.st-card button:disabled{opacity:.35;cursor:default}
.st-card button.buy{border-color:#7ee081}.st-card button.sell{border-color:#ffb347}
.st-foot{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px;justify-content:space-between}
.pr-hud .pr-bar{width:min(150px,26vw)}.st-radar{position:absolute;left:12px;top:112px;width:120px;height:120px;border-radius:50%;background:rgba(8,12,34,.6);border:1px solid rgba(255,255,255,.25)}
@media (max-width:640px){.st-radar{display:none}.st-row{grid-template-columns:1fr auto}.st-row .st-btns{grid-column:1 / -1}}
`;
const fmt = (n) => Math.round(n).toLocaleString('en-US');

export class Hud {
  constructor(game, { goal }) {
    const ui = this.ui = game.ui; this.game = game; this.goal = goal;
    document.head.append(el('style', { text: css }));
    this.credits = ui.chip('tl', 'CREDITS', '0'); this.cargo = ui.chip('tl', 'HOLD', '0/20');
    this.fuel = ui.bar('tr', 'FUEL'); this.hull = ui.bar('tr', 'HULL');
    this.near = ui.chip('tc', 'NEAREST', '-'); this.hint = ui.slots.bottom.appendChild(el('span', { class: 'pr-chip', style: 'display:none;color:#ffd166', text: '' }));
    this.goalChip = ui.chip('tc', 'GOAL', fmt(goal));
    this.radar = el('canvas', { width: 120, height: 120, class: 'st-radar', 'aria-hidden': 'true' }); ui.hud.append(this.radar);
    this.panel = el('div', { class: 'st-panel hidden', role: 'dialog', 'aria-label': 'Station trade' }); ui.root.append(this.panel); this.open = false;
  }
  update(s) {
    this.credits.set(fmt(s.credits)); this.cargo.set(`${s.used}/${s.cap}`); this.fuel.set(s.fuel / s.maxFuel); this.hull.set(s.hull / s.maxHull);
    this.near.set(s.near ? `${s.near.name} ${Math.round(s.near.d)}m ${s.near.arrow}` : '-');
    this.hint.style.display = s.hint ? 'inline-flex' : 'none'; if (s.hint) this.hint.textContent = s.hint;
    this.drawRadar(s);
  }
  drawRadar(s) {
    if (innerWidth <= 640) return;
    const g = this.radar.getContext('2d'), W = 120, c = W / 2, k = 0.12;       // 0.12 px per world unit: about 500 units to the edge
    g.clearRect(0, 0, W, W); g.strokeStyle = 'rgba(255,255,255,.18)'; g.beginPath(); g.arc(c, c, c - 2, 0, 7); g.arc(c, c, c / 2, 0, 7); g.stroke();
    const to = (x, z) => { const dx = x - s.x, dz = z - s.z, cs = Math.cos(s.heading), sn = Math.sin(s.heading); const rx = dx * cs - dz * sn, rz = dx * sn + dz * cs; let px = rx * k, py = -rz * k; const d = Math.hypot(px, py), m = c - 6; if (d > m) { px *= m / d; py *= m / d; } return [c + px, c + py, d > m]; };
    for (const st of s.stations) { const [x, y, edge] = to(st.x, st.z); g.fillStyle = edge ? 'rgba(255,200,90,.6)' : '#ffc85a'; g.fillRect(x - 3, y - 3, 6, 6); }
    for (const p of s.pirates) { const [x, y] = to(p.x, p.z); g.fillStyle = '#ff5a5a'; g.beginPath(); g.arc(x, y, 3, 0, 7); g.fill(); }
    g.fillStyle = '#6be3ff'; g.beginPath(); g.moveTo(c, c - 6); g.lineTo(c - 4, c + 4); g.lineTo(c + 4, c + 4); g.fill();
  }
  close() { this.open = false; this.panel.classList.add('hidden'); }
  /** The trade screen for a station. `api` has the game's actions; every click calls one and re-renders. */
  openTrade(st, market, hold, api) {
    this.open = true; this.panel.classList.remove('hidden');
    const render = () => {
      const sid = st.def.id, rows = GOOD_IDS.map((g) => {
        const ask = market.ask(sid, g), bid = market.bid(sid, g), have = hold.cargo[g] || 0, base = GOODS[g].base, p = market.price(sid, g);
        const tag = p < base * 0.9 ? el('span', { class: 'tag cheap', text: 'CHEAP' }) : p > base * 1.2 ? el('span', { class: 'tag dear', text: 'DEAR' }) : null;
        const b = (label, cls, on, off) => el('button', { class: cls, type: 'button', text: label, disabled: off ? '' : null, onClick: () => { on(); render(); } });
        return el('div', { class: 'st-row' }, [
          el('div', {}, [el('b', { text: GOODS[g].name }), tag, el('div', { class: 'st-price', text: `buy ${ask}  ·  sell ${bid}` })].filter(Boolean)),
          el('div', { class: 'st-have', text: String(have), 'aria-label': `${have} in hold` }),
          el('div', { class: 'st-btns' }, [
            b('BUY 1', 'buy', () => api.buy(g, 1), hold.credits < ask || hold.cargoUsed() >= hold.cap), b('BUY 5', 'buy', () => api.buy(g, 5), hold.credits < ask || hold.cargoUsed() >= hold.cap),
            b('SELL 1', 'sell', () => api.sell(g, 1), !have), b('SELL ALL', 'sell', () => api.sell(g, 999), !have),
          ]),
        ]);
      });
      const up = hold.upgrades < CARGO_UPGRADE.max;
      const foot = el('div', { class: 'st-foot' }, [
        el('button', { type: 'button', text: `REFUEL ${FUEL_PRICE}/unit`, disabled: hold.fuel >= hold.maxFuel - 0.5 || hold.credits < FUEL_PRICE ? '' : null, onClick: () => { api.refuel(); render(); } }),
        el('button', { type: 'button', text: `REPAIR ${REPAIR_PRICE}/hp`, disabled: hold.hull >= hold.maxHull - 0.5 || hold.credits < REPAIR_PRICE ? '' : null, onClick: () => { api.repair(); render(); } }),
        el('button', { type: 'button', text: up ? `BIGGER HOLD +${CARGO_UPGRADE.add} (${CARGO_UPGRADE.cost})` : 'HOLD AT MAX', disabled: !up || hold.credits < CARGO_UPGRADE.cost ? '' : null, onClick: () => { api.upgrade(); render(); } }),
        el('button', { type: 'button', class: 'sell', text: 'UNDOCK  [E]', onClick: () => api.undock() }),
      ]);
      const chip = (l, v) => el('span', { class: 'pr-chip' }, [el('small', { text: l }), el('span', { text: v })]);
      const card = el('div', { class: 'st-card' }, [
        el('h2', { text: st.def.name }), el('p', { text: `${st.def.blurb}. Cheap here: ${st.def.make.map((g) => GOODS[g].name).join(', ')}. Wanted here: ${st.def.want.map((g) => GOODS[g].name).join(', ')}.` }),
        el('div', { class: 'st-status' }, [chip('CREDITS', fmt(hold.credits)), chip('HOLD', `${hold.cargoUsed()}/${hold.cap}`), chip('FUEL', `${Math.round(hold.fuel)}/${hold.maxFuel}`), chip('HULL', `${Math.round(hold.hull)}/${hold.maxHull}`), chip('GOAL', fmt(this.goal))]),
        ...rows, foot,
      ]);
      this.panel.replaceChildren(card); const first = card.querySelector('button:not(:disabled)'); if (first && !this._focused) { first.focus({ preventScroll: true }); this._focused = true; }
    };
    this._focused = false; render();
  }
}
