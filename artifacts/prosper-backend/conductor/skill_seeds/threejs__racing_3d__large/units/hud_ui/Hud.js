// Racing HUD on the runtime's UI kit: speed, lap, position, lap time, countdown banner, minimap, wrong-way warning.
import { el } from '../runtime/index.js';

export class Hud {
  constructor(game, track) {
    const ui = this.ui = game.ui;
    this.speed = ui.chip('tl', 'KM/H', 0);
    this.lap = ui.chip('tc', 'LAP', '1/3');
    this.pos = ui.chip('tr', 'POS', '1/4');
    this.time = ui.chip('tr', 'TIME', '0:00.0');
    this.boost = ui.bar('tl', 'BOOST');
    this.canvas = el('canvas', { width: 150, height: 150, style: 'position:absolute;left:16px;bottom:16px;width:150px;height:150px;border-radius:12px;background:rgba(8,12,34,.6);border:1px solid rgba(255,255,255,.25)' });
    ui.hud.append(this.canvas);
    this.track = track;
    const xs = track.pts.map((p) => p.x), zs = track.pts.map((p) => p.z);
    this.min = [Math.min(...xs), Math.min(...zs)]; this.span = Math.max(Math.max(...xs) - this.min[0], Math.max(...zs) - this.min[1]) * 1.12;
    this.wrong = ui.slots.bottom.appendChild(el('span', { class: 'pr-chip', style: 'display:none;color:#ff4d6d', text: 'WRONG WAY' }));
  }
  fmt(t) { if (!isFinite(t)) return '-:--.-'; const m = Math.floor(t / 60); return `${m}:${(t - m * 60).toFixed(1).padStart(4, '0')}`; }
  update(race, player, cars) {
    this.speed.set(player.kmh());
    this.lap.set(`${Math.min(race.laps, Math.max(1, player.lap + 1))}/${race.laps}`);
    this.pos.set(`${race.position(player)}/${cars.length}`);
    this.time.set(this.fmt(race.time));
    this.boost.set(player.boostCd > 0 ? 1 - player.boostCd / player.spec.boostCooldown : 1);
    this.wrong.style.display = player.speed > 8 && player.vel.dot(this.track.tan[player.index]) < -4 ? 'inline-flex' : 'none';
    const g = this.canvas.getContext('2d'), W = 150, k = (W - 20) / this.span;
    g.clearRect(0, 0, W, W); g.lineWidth = 5; g.lineJoin = 'round'; g.strokeStyle = 'rgba(255,255,255,.45)'; g.beginPath();
    const P = (p) => [10 + (p.x - this.min[0]) * k, 10 + (p.z - this.min[1]) * k];
    this.track.pts.forEach((p, i) => { const [x, y] = P(p); i ? g.lineTo(x, y) : g.moveTo(x, y); });
    g.closePath(); g.stroke();
    for (const c of cars) { const [x, y] = P(c.pos); g.fillStyle = c.player ? '#35e0ff' : '#ff2e9a'; g.beginPath(); g.arc(x, y, c.player ? 5 : 3.5, 0, 7); g.fill(); }
  }
}
